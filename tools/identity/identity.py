"""Identity engine: role cards, tenure events, brief routing and views."""

from __future__ import annotations

import contextlib
import sys
sys.dont_write_bytecode = True
from pathlib import Path

IDENTITY_MODULE_DIR = Path(__file__).resolve().parent
if str(IDENTITY_MODULE_DIR) not in sys.path:
    sys.path.insert(0, str(IDENTITY_MODULE_DIR))

import lib
import host_core

from identity_common import (
    HANDOFF_RE,
    created,
    current_view,
    history_days,
    history_view,
    identity_dir,
    protocol_path,
    roles_dir,
)
import identity_card as card
import identity_tenure as tenure
import identity_views as views

WRITE_LOCK_TIMEOUT = 5.0


@contextlib.contextmanager
def _write_lock(ctx):
    lock = ctx.path("tmp", "cache", "identity", "identity.lock")
    try:
        with ctx.host.lock.exclusive(lock, timeout=WRITE_LOCK_TIMEOUT):
            yield
    except host_core.HostUnavailable as exc:
        raise lib.WorkspaceError(f"identity: write lock unavailable: {exc}") from exc


def _locked(handler):
    def wrapped(ctx, argv):
        with _write_lock(ctx):
            return handler(ctx, argv)

    return wrapped


def _parse(
    argv: list[str],
    verb: str,
    *,
    required: tuple[str, ...] = (),
    optional: tuple[str, ...] = (),
) -> tuple[str, dict[str, str]]:
    ident: str | None = None
    values: dict[str, str] = {}
    index = 0
    while index < len(argv):
        value = argv[index]
        if value.startswith("--"):
            name = value[2:]
            if name not in required and name not in optional:
                raise lib.UsageError(f"identity {verb}: unknown option {value!r}")
            if name in values:
                raise lib.UsageError(f"identity {verb}: --{name} is given twice")
            if index + 1 >= len(argv) or argv[index + 1].startswith("--"):
                raise lib.UsageError(f"identity {verb}: --{name} needs a value")
            values[name] = argv[index + 1]
            index += 2
            continue
        if ident is not None:
            raise lib.UsageError(f"identity {verb}: exactly one ID is required")
        ident = value
        index += 1
    if ident is None:
        raise lib.UsageError(f"identity {verb}: an ID is required")
    for name in required:
        if name not in values:
            raise lib.UsageError(f"identity {verb}: --{name} is required")
        if not values[name].strip():
            raise lib.UsageError(f"identity {verb}: --{name} must not be empty")
    return ident, values


def _session(ctx, verb: str) -> str:
    session = ctx.session
    if not session:
        raise lib.UsageError(f"identity {verb}: [host].session_env is not set")
    return session


def _require_card_valid(ctx, role: str) -> dict:
    record = card.load_card(ctx, role)
    schema = card.kind(ctx, str(record["fm"].get("kind", "")))
    problems = card.problems(ctx, record, schema)
    if problems:
        raise lib.Refused(f"identity: role card {role} is invalid; run `identity check`")
    return record


def _load_state(ctx) -> tuple[list[dict], list[dict], dict[str, dict]]:
    card.kind(ctx, "persona")
    cards = card.all_cards(ctx)
    card_map = {record["name"]: record for record in cards}
    events, parse_problems = tenure.scan_events(ctx)
    if parse_problems:
        raise lib.Refused("identity: tenure state is invalid; run `identity check`")
    sessions = lib.read_session_ledger(ctx.host)
    record_problems: list[str] = []
    for record in events:
        record_problems.extend(tenure.record_problems(ctx, record, card_map, sessions))
    if record_problems:
        raise lib.Refused("identity: tenure state is invalid; run `identity check`")
    state, replay_problems = tenure.replay(events, cards)
    if replay_problems:
        raise lib.Refused("identity: tenure state is invalid; run `identity check`")
    return cards, events, state


def problems(ctx) -> list[str]:
    problems: list[str] = []
    fs = ctx.host.fs
    if not fs.exists(identity_dir(ctx)):
        return ["identity: DECL-1 .agents/identity is missing"]
    try:
        card.load_kinds(ctx)
        schema = card.kind(ctx, "persona")
    except lib.UsageError as exc:
        return [f"identity: {exc}"]
    allowed = {"roles", "tenures", "current.md", "history.md"}
    for entry in sorted(fs.list_dir(identity_dir(ctx))):
        if entry.name not in allowed:
            problems.append(
                f"{entry.name}: PLACE-1 only roles/, tenures/, current.md and history.md belong in .agents/identity"
            )
    scanned_cards, card_parse_problems = card.scan_cards(ctx)
    problems.extend(card_parse_problems)
    cards: list[dict] = []
    card_map: dict[str, dict] = {}
    for record in scanned_cards:
        cards.append(record)
        card_map[record["name"]] = record
        problems.extend(card.problems(ctx, record, schema))
    scanned_events, event_parse_problems = tenure.scan_events(ctx)
    problems.extend(event_parse_problems)
    sessions = lib.read_session_ledger(ctx.host)
    valid_events: list[dict] = []
    for record in scanned_events:
        found = tenure.record_problems(ctx, record, card_map, sessions)
        if found:
            problems.extend(found)
        else:
            valid_events.append(record)
    state, replay_problems = tenure.replay(valid_events, cards)
    problems.extend(replay_problems)
    expected_current = views.render_current(ctx, cards, scanned_events, state)
    expected_history = views.render_history(ctx, cards, scanned_events, history_days(ctx.config))
    for path, expected in ((current_view(ctx), expected_current), (history_view(ctx), expected_history)):
        if not fs.exists(path):
            problems.append(f"{path.name}: GEN-1 the view is missing; run `identity fold`")
        else:
            actual = fs.read_text(path)
            expected_lines = [line for line in expected.splitlines() if not line.startswith("Generated by `")]
            actual_lines = [line for line in actual.splitlines() if not line.startswith("Generated by `")]
            if expected_lines != actual_lines:
                problems.append(f"{path.name}: GEN-1 the view does not match a fresh run")
    return problems


@_locked
def cmd_new(ctx, argv: list[str]) -> int:
    if len(argv) != 2 or argv[0] != "--display" or not argv[1].strip():
        raise lib.UsageError("identity new: --display <name> is required")
    display = " ".join(argv[1].split())
    card.kind(ctx, "persona")
    _load_state(ctx)
    schema = card.kind(ctx, "persona")
    fs = ctx.host.fs
    roles = roles_dir(ctx)
    fs.mkdir(roles)
    value = ctx.new_id(schema.prefix, int(ctx.config["ids"]["prefix_length"]), roles)
    fs.write_text_atomic(roles / f"{value}.md", card.card_text(display, schema))
    cards, events, state = _load_state(ctx)
    views.fold(ctx, cards, events, state)
    print(value)
    return 0


def _route_lines(ctx, role: str, state: dict[str, dict]) -> list[str]:
    info = state[role]
    role_state = "vacant" if info["holder"] is None else ("offered" if info["open_offer"] else "active")
    effective = info["effective"]
    offer = info["open_offer"]
    rows = [
        ("role", role),
        ("persona", card.load_card(ctx, role)["h1"]),
        ("created", created(role)),
        ("kind", card.load_card(ctx, role)["fm"].get("kind")),
        ("state", role_state),
        ("holder", info["holder"] or "none"),
        ("tenure", effective["name"] if effective else "none"),
        ("since", lib.view_stamp(effective["fm"].get("at")) if effective else "none"),
    ]
    if offer is None:
        rows.append(("open offer", "none"))
    else:
        rows.append(
            (
                "open offer",
                f"{offer['name']} (from {offer['fm'].get('from')}, handoff {offer['fm'].get('handoff')})",
            )
        )
    rows.append(("handoff", info["handoff"] or "none"))
    return [f"{label}: {value}" for label, value in rows]


def cmd_brief(ctx, argv: list[str]) -> int:
    if argv:
        raise lib.UsageError("identity brief: takes no arguments")
    fs = ctx.host.fs
    if not fs.exists(identity_dir(ctx)):
        print("role: none")
        print("state: anonymous" if ctx.session else "state: no-session")
        print("roles: 0")
        if ctx.session:
            print("You are anonymous; do not claim or represent any role.")
        return 0
    cards, events, state = _load_state(ctx)
    session = ctx.session
    role = tenure.role_for_session(state, session)
    if role is None:
        print("role: none")
        print("state: anonymous" if session else "state: no-session")
        print(f"roles: {len(cards)}")
        if session:
            print("You are anonymous; do not claim or represent any role.")
        for item in sorted(state):
            info = state[item]
            if info["holder"]:
                print(
                    f"active: {item}  {card.load_card(ctx, item)['h1']}  — {info['holder']}"
                )
            if info["open_offer"]:
                offer = info["open_offer"]
                print(
                    f"open offer: {item}  {offer['name']}  — {offer['fm'].get('from')} → pending"
                )
        return 0
    record = _require_card_valid(ctx, role)
    info = state[role]
    print(f"role: {role}")
    print(f"persona: {record['h1']}")
    print(f"state: {'offered' if info['open_offer'] else 'active'}")
    print(f"tenure: {info['effective']['name']}")
    print(f"holder: {info['holder']}")
    print(f"since: {lib.view_stamp(info['effective']['fm'].get('at'))}")
    print(f"handoff: {info['handoff'] or 'none'}")
    if info["open_offer"] is None:
        print("open offer: none")
    else:
        offer = info["open_offer"]
        print(
            f"open offer: {offer['name']} (from {offer['fm'].get('from')}, handoff {offer['fm'].get('handoff')})"
        )
    print()
    print(
        "You are the current holder of this role. Adopt this charter: let its Voice, "
        "Owns, Leaves, Overreach and Anchors shape how you act and decide. "
        "This charter is not tool permission. Re-run `identity brief` after context "
        "compaction or a long gap."
    )
    print()
    print(record["body"])
    print()
    print(f"Routes: identity show {role} · identity history {role}")
    if info["handoff"]:
        print(f"Handoff: {info['handoff']}")
    return 0


def cmd_list(ctx, argv: list[str]) -> int:
    if argv:
        raise lib.UsageError("identity list: takes no arguments")
    cards = card.all_cards(ctx)
    if not cards:
        print("identity: no roles")
        return 0
    _cards, _events, state = _load_state(ctx)
    for record in sorted(cards, key=lambda item: item["name"]):
        role = record["name"]
        info = state[role]
        if info["holder"] is None:
            label = "vacant"
        elif info["open_offer"] is not None:
            label = f"offered ({info['holder']})"
        else:
            label = f"active ({info['holder']})"
        print(f"{role}  {created(role)}  {record['h1']}  {label}")
    return 0


def cmd_show(ctx, argv: list[str]) -> int:
    if len(argv) != 1 or argv[0].startswith("--"):
        raise lib.UsageError("identity show: exactly one ID is required")
    role = argv[0]
    record = card.load_card(ctx, role)
    _cards, _events, state = _load_state(ctx)
    for line in _route_lines(ctx, role, state):
        print(line)
    print(f"history: identity history {role}")
    print()
    print(record["body"])
    return 0


def _event_line(record: dict) -> str:
    fm = record["fm"]
    source = fm.get("from")
    target = fm.get("to")
    source_text = "—" if source is None else source
    target_text = "—" if target is None else target
    parts = [
        record["name"],
        str(fm.get("event")),
        f"{source_text} -> {target_text}",
        lib.view_stamp(fm.get("at")),
    ]
    if fm.get("offer"):
        parts.append(f"offer={fm.get('offer')}")
    if fm.get("handoff"):
        parts.append(f"handoff={fm.get('handoff')}")
    if fm.get("reason"):
        parts.append(f"reason={fm.get('reason')}")
    if fm.get("synthesis"):
        parts.append(f"synthesis={fm.get('synthesis')}")
    if tenure.boolean_value(fm.get("forced")) is True:
        parts.append("forced=true")
    return "  ".join(parts)


def cmd_history(ctx, argv: list[str]) -> int:
    if len(argv) != 1 or argv[0].startswith("--"):
        raise lib.UsageError("identity history: exactly one ID is required")
    role = argv[0]
    card.load_card(ctx, role)
    _cards, events, _state = _load_state(ctx)
    rows = [record for record in events if record["fm"].get("role") == role]
    if not rows:
        print("identity: no tenure events")
        return 0
    for record in sorted(rows, key=lambda item: item["name"]):
        print(_event_line(record))
    return 0


def _append_and_fold(ctx, cards: list[dict], role: str, **kwargs) -> str:
    events = tenure.events(ctx)
    value, record = tenure.prepare_event(ctx, role=role, **kwargs)
    card_map = {item["name"]: item for item in cards}
    sessions = lib.read_session_ledger(ctx.host)
    rendered = tenure.render_event(record)
    try:
        parsed_fm, parsed_body = lib.parse_markdown(rendered)
    except lib.WorkspaceError as exc:
        raise lib.UsageError("identity: tenure event cannot be represented safely") from exc
    parsed = {
        **record,
        "fm": parsed_fm,
        "body": parsed_body,
        "h1": lib.first_h1(parsed_body) or "",
    }
    if _normalized_fields(parsed_fm) != _normalized_fields(record["fm"]):
        raise lib.UsageError("identity: tenure event cannot be represented safely")
    found = tenure.record_problems(ctx, parsed, card_map, sessions)
    if found:
        raise lib.Refused("identity: tenure state is invalid; run `identity check`")
    next_events = sorted(events + [parsed], key=lambda item: item["name"])
    state, replay_problems = tenure.replay(next_events, cards)
    if replay_problems:
        raise lib.Refused("identity: tenure state is invalid; run `identity check`")
    tenure.write_event(ctx, parsed)
    views.fold(ctx, cards, next_events, state)
    return value


def _normalized_fields(fm: dict) -> dict:
    values = dict(fm)
    values["generation"] = tenure.integer_value(fm.get("generation"))
    values["forced"] = tenure.boolean_value(fm.get("forced"))
    return values


@_locked
def cmd_assume(ctx, argv: list[str]) -> int:
    role, _values = _parse(argv, "assume")
    session = _session(ctx, "assume")
    cards, _events, state = _load_state(ctx)
    if role not in state:
        raise lib.UsageError(f"identity assume: no role {role!r}")
    _require_card_valid(ctx, role)
    info = state[role]
    if info["holder"] is not None or info["open_offer"] is not None:
        raise lib.Refused("identity assume: the role is not vacant; use `identity offer`/`accept` or `recover`")
    if tenure.role_for_session(state, session) is not None:
        raise lib.Refused("identity assume: the current session already holds a role")
    value = _append_and_fold(
        ctx,
        cards,
        role,
        event="assume",
        generation=info["generation"] + 1,
        from_session=None,
        to_session=session,
        offer=None,
        handoff=None,
        written_by=session,
        forced=False,
    )
    print(value)
    return 0


@_locked
def cmd_offer(ctx, argv: list[str]) -> int:
    role, values = _parse(argv, "offer", required=("handoff",))
    session = _session(ctx, "offer")
    handoff = values["handoff"].strip()
    if not HANDOFF_RE.match(handoff):
        raise lib.UsageError("identity offer: --handoff must be an HND ID")
    cards, _events, state = _load_state(ctx)
    if role not in state:
        raise lib.UsageError(f"identity offer: no role {role!r}")
    _require_card_valid(ctx, role)
    info = state[role]
    if info["holder"] is None or info["open_offer"] is not None:
        raise lib.Refused("identity offer: the role is not active or already has an open offer")
    if info["holder"] != session:
        raise lib.Refused("identity offer: the current session is not the holder")
    value = _append_and_fold(
        ctx,
        cards,
        role,
        event="offer",
        generation=info["generation"] + 1,
        from_session=session,
        to_session=None,
        offer=None,
        handoff=handoff,
        written_by=session,
        forced=False,
    )
    print(value)
    return 0


@_locked
def cmd_accept(ctx, argv: list[str]) -> int:
    role, values = _parse(argv, "accept", required=("synthesis",))
    session = _session(ctx, "accept")
    synthesis = " ".join(values["synthesis"].split())
    cards, _events, state = _load_state(ctx)
    if role not in state:
        raise lib.UsageError(f"identity accept: no role {role!r}")
    _require_card_valid(ctx, role)
    info = state[role]
    offer = info["open_offer"]
    if info["holder"] is None or offer is None:
        raise lib.Refused("identity accept: the role has no open offer")
    if session == info["holder"]:
        raise lib.Refused("identity accept: the current holder cannot accept its own offer")
    if tenure.role_for_session(state, session) is not None:
        raise lib.Refused("identity accept: the current session already holds a role")
    value = _append_and_fold(
        ctx,
        cards,
        role,
        event="accept",
        generation=tenure.integer_value(offer["fm"]["generation"]),
        from_session=info["holder"],
        to_session=session,
        offer=offer["name"],
        handoff=None,
        written_by=session,
        synthesis=synthesis,
        forced=False,
    )
    print(value)
    return 0


@_locked
def cmd_withdraw(ctx, argv: list[str]) -> int:
    role, values = _parse(argv, "withdraw", required=("reason",))
    session = _session(ctx, "withdraw")
    reason = " ".join(values["reason"].split())
    cards, _events, state = _load_state(ctx)
    if role not in state:
        raise lib.UsageError(f"identity withdraw: no role {role!r}")
    _require_card_valid(ctx, role)
    info = state[role]
    offer = info["open_offer"]
    if info["holder"] is None or offer is None:
        raise lib.Refused("identity withdraw: the role has no open offer")
    if info["holder"] != session:
        raise lib.Refused("identity withdraw: the current session is not the holder")
    value = _append_and_fold(
        ctx,
        cards,
        role,
        event="withdraw",
        generation=tenure.integer_value(offer["fm"]["generation"]),
        from_session=session,
        to_session=None,
        offer=offer["name"],
        handoff=None,
        written_by=session,
        reason=reason,
        forced=False,
    )
    print(value)
    return 0


@_locked
def cmd_release(ctx, argv: list[str]) -> int:
    role, values = _parse(argv, "release", required=("reason",))
    session = _session(ctx, "release")
    reason = " ".join(values["reason"].split())
    cards, _events, state = _load_state(ctx)
    if role not in state:
        raise lib.UsageError(f"identity release: no role {role!r}")
    _require_card_valid(ctx, role)
    info = state[role]
    if info["holder"] is None or info["open_offer"] is not None:
        raise lib.Refused("identity release: the role is not active or has an open offer")
    if info["holder"] != session:
        raise lib.Refused("identity release: the current session is not the holder")
    value = _append_and_fold(
        ctx,
        cards,
        role,
        event="release",
        generation=info["generation"] + 1,
        from_session=session,
        to_session=None,
        offer=None,
        handoff=None,
        written_by=session,
        reason=reason,
        forced=False,
    )
    print(value)
    return 0


@_locked
def cmd_recover(ctx, argv: list[str]) -> int:
    role, values = _parse(argv, "recover", required=("reason",))
    session = _session(ctx, "recover")
    reason = " ".join(values["reason"].split())
    cards, _events, state = _load_state(ctx)
    if role not in state:
        raise lib.UsageError(f"identity recover: no role {role!r}")
    _require_card_valid(ctx, role)
    info = state[role]
    if info["holder"] is None or info["open_offer"] is not None:
        raise lib.Refused("identity recover: the role is not active or has an open offer")
    if session == info["holder"]:
        raise lib.Refused("identity recover: the current holder already holds the role")
    if tenure.role_for_session(state, session) is not None:
        raise lib.Refused("identity recover: the current session already holds a role")
    value = _append_and_fold(
        ctx,
        cards,
        role,
        event="recover",
        generation=info["generation"] + 1,
        from_session=info["holder"],
        to_session=session,
        offer=None,
        handoff=None,
        written_by=session,
        reason=reason,
        forced=True,
    )
    print(value)
    return 0


@_locked
def cmd_fold(ctx, argv: list[str]) -> int:
    if argv:
        raise lib.UsageError("identity fold: takes no arguments")
    cards, events, state = _load_state(ctx)
    views.fold(ctx, cards, events, state)
    print("identity: fold written")
    return 0


@_locked
def cmd_read(ctx, argv: list[str]) -> int:
    all_rows = "--all" in argv
    days_value = None
    values: list[str] = []
    index = 0
    while index < len(argv):
        value = argv[index]
        if value == "--all":
            index += 1
            continue
        if value == "--days":
            if index + 1 >= len(argv):
                raise lib.UsageError("identity read: --days needs a value")
            days_value = argv[index + 1]
            index += 2
            continue
        if value.startswith("--"):
            raise lib.UsageError(f"identity read: unknown flag {value!r}")
        values.append(value)
        index += 1
    if len(values) > 1:
        raise lib.UsageError("identity read: view must be current or history")
    view = values[0] if values else "current"
    if view not in ("current", "history"):
        raise lib.UsageError("identity read: view must be current or history")
    if all_rows and view != "history":
        raise lib.UsageError("identity read: --all applies to history")
    if days_value is not None and view != "history":
        raise lib.UsageError("identity read: --days applies to history")
    if all_rows and days_value is not None:
        raise lib.UsageError("identity read: --all and --days are mutually exclusive")
    if view == "history" and (all_rows or days_value is not None):
        cards, events, _state = _load_state(ctx)
        if all_rows:
            print(views.render_history(ctx, cards, events, history_days(ctx.config), show_all=True), end="")
            return 0
        try:
            days = int(days_value or "")
        except ValueError as exc:
            raise lib.UsageError("identity read: --days must be a positive integer") from exc
        if days <= 0:
            raise lib.UsageError("identity read: --days must be a positive integer")
        print(views.render_history(ctx, cards, events, days), end="")
        return 0
    path = current_view(ctx) if view == "current" else history_view(ctx)
    fs = ctx.host.fs
    if not fs.exists(path):
        raise lib.UsageError(f"identity read: {path.name} is missing; run `identity fold`")
    sys.stdout.write(fs.read_text(path))
    return 0


@_locked
def cmd_check(ctx, argv: list[str]) -> int:
    if argv:
        raise lib.UsageError("identity check: takes no arguments")
    found = problems(ctx)
    for problem in found:
        print(problem)
    print(f"identity check: {len(found)} problem(s)")
    return 1 if found else 0


def check(ctx) -> list[str]:
    with _write_lock(ctx):
        return problems(ctx)


HANDLERS = {
    ("new",): cmd_new,
    ("brief",): cmd_brief,
    ("list",): cmd_list,
    ("show",): cmd_show,
    ("assume",): cmd_assume,
    ("offer",): cmd_offer,
    ("accept",): cmd_accept,
    ("withdraw",): cmd_withdraw,
    ("release",): cmd_release,
    ("recover",): cmd_recover,
    ("history",): cmd_history,
    ("fold",): cmd_fold,
    ("read",): cmd_read,
    ("check",): cmd_check,
}


def extra_commands(ctx) -> list[dict]:
    return lib.protocol_commands(protocol_path(ctx), HANDLERS)
