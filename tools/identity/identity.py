"""Identity engine: persona cards, lease entries and generated views."""

from __future__ import annotations

import re
import sys
sys.dont_write_bytecode = True
import tomllib
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import lib

IDENTITY_DIR = lib.ROOT / ".agents" / "identity"
ENTRIES = IDENTITY_DIR / "entries"
LEASES = IDENTITY_DIR / "leases"
CURRENT = IDENTITY_DIR / "current.md"
HISTORY = IDENTITY_DIR / "history.md"
KINDS_DIR = Path(__file__).resolve().parent / "kinds"
LEASE_SCHEMA = Path(__file__).resolve().parent / "lease.toml"

ID_RE = re.compile(r"^(?P<prefix>[A-Z]{3})(?P<stamp>\d{8}T\d{6}Z)(?P<suffix>[0-9A-Z]{4})$")
LEASE_RE = re.compile(r"^LSE\d{8}T\d{6}Z[0-9A-Z]{4}$")
SESSION_RE = re.compile(r"^session-[A-Za-z0-9][A-Za-z0-9._-]*$")
SUC_RE = re.compile(r"^SUC\d{8}T\d{6}Z[0-9A-Z]{4}$")
FILL = "<!-- fill:"
SECTION_TYPES = ("paragraph", "bullets", "recipient-bullets")
LEASE_TYPES = ("lease-id", "timestamp", "identity", "session", "succession", "text")


@dataclass(frozen=True)
class Section:
    name: str
    type: str
    required: bool
    summary: str


@dataclass(frozen=True)
class Kind:
    name: str
    prefix: str
    summary: str
    gloss: bool
    sections: list[Section]


@dataclass(frozen=True)
class LeaseField:
    name: str
    type: str
    required: bool
    summary: str


def load_kinds(config: dict) -> list[Kind]:
    registered = lib.prefix_registry(config)
    kinds: list[Kind] = []
    for manifest in sorted(KINDS_DIR.glob("*/kind.toml")):
        with manifest.open("rb") as handle:
            data = tomllib.load(handle)
        where = f"identity/kinds/{manifest.parent.name}/kind.toml"
        if data.get("schema") != 1:
            raise lib.UsageError(f"{where}: schema must be 1")
        name = data.get("kind")
        if not name or name != manifest.parent.name:
            raise lib.UsageError(f"{where}: kind must match the folder")
        prefix = data.get("prefix")
        if not prefix or len(prefix) != int(config["ids"]["prefix_length"]):
            raise lib.UsageError(f"{where}: prefix must match prefix_length")
        if registered.get(prefix) != name:
            raise lib.UsageError(f"{where}: prefix {prefix} is not registered for {name}")
        raw_sections = data.get("sections")
        if not isinstance(raw_sections, list) or not raw_sections:
            raise lib.UsageError(f"{where}: sections must be a non-empty list")
        sections: list[Section] = []
        names: set[str] = set()
        for entry in raw_sections:
            section_name = entry.get("name")
            section_type = entry.get("type")
            if not section_name or section_name in names:
                raise lib.UsageError(f"{where}: section names must be non-empty and unique")
            if section_type not in SECTION_TYPES:
                raise lib.UsageError(f"{where}: section {section_name} has an unknown type")
            if not entry.get("summary"):
                raise lib.UsageError(f"{where}: section {section_name} needs a summary")
            names.add(section_name)
            sections.append(
                Section(
                    name=section_name,
                    type=section_type,
                    required=bool(entry.get("required", True)),
                    summary=entry["summary"],
                )
            )
        if not data.get("summary"):
            raise lib.UsageError(f"{where}: summary is required")
        kinds.append(
            Kind(
                name=name,
                prefix=prefix,
                summary=data["summary"],
                gloss=bool(data.get("gloss", False)),
                sections=sections,
            )
        )
    if not kinds:
        raise lib.UsageError("identity: no kinds found")
    return kinds


def load_lease_schema() -> list[LeaseField]:
    with LEASE_SCHEMA.open("rb") as handle:
        data = tomllib.load(handle)
    if data.get("schema") != 1:
        raise lib.UsageError("identity/lease.toml: schema must be 1")
    raw_fields = data.get("fields")
    if not isinstance(raw_fields, list) or not raw_fields:
        raise lib.UsageError("identity/lease.toml: fields must be a non-empty list")
    fields: list[LeaseField] = []
    names: set[str] = set()
    for entry in raw_fields:
        name = entry.get("name")
        field_type = entry.get("type")
        if not name or name in names:
            raise lib.UsageError("identity/lease.toml: field names must be non-empty and unique")
        if field_type not in LEASE_TYPES:
            raise lib.UsageError(f"identity/lease.toml: field {name} has an unknown type")
        if not entry.get("summary"):
            raise lib.UsageError(f"identity/lease.toml: field {name} needs a summary")
        names.add(name)
        fields.append(
            LeaseField(
                name=name,
                type=field_type,
                required=bool(entry.get("required", True)),
                summary=entry["summary"],
            )
        )
    return fields


def _kind(config: dict, name: str = "persona") -> Kind:
    for kind in load_kinds(config):
        if kind.name == name:
            return kind
    raise lib.UsageError(f"identity: no kind {name!r}")


def _created(value: str) -> str:
    match = ID_RE.match(value) or LEASE_RE.match(value)
    if not match:
        return "?"
    stamp = match.group(2) if match.re is ID_RE else value[3:19]
    try:
        when = datetime.strptime(stamp, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return "?"
    return when.astimezone().isoformat(timespec="minutes")


def _flag(argv: list[str], name: str, required: bool = True) -> str | None:
    for index, value in enumerate(argv):
        if value == f"--{name}":
            if index + 1 >= len(argv):
                raise lib.UsageError(f"identity: --{name} needs a value")
            return argv[index + 1]
    if required:
        raise lib.UsageError(f"identity: --{name} is required")
    return None


def _first(argv: list[str]) -> str:
    for value in argv:
        if not value.startswith("--"):
            return value
    raise lib.UsageError("identity: an ID is required")


def _display_of(body: str) -> str:
    return lib.first_h1(body) or ""


def _card_text(display: str, kind: Kind) -> str:
    lines = ["---", f"kind: {kind.name}", "---", "", f"# {display}", ""]
    for section in kind.sections:
        lines.append(f"## {section.name}")
        marker = f"<!-- fill: {section.summary} -->"
        if section.type in ("bullets", "recipient-bullets"):
            lines.append(f"- {marker}")
        else:
            lines.append(marker)
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _parse_card(path: Path) -> dict:
    fields, body = lib.parse_markdown(lib.host().fs.read_text(path))
    return {
        "path": path,
        "name": path.stem,
        "fm": fields,
        "body": body,
        "h1": _display_of(body),
        "sections": lib.sections(body),
    }


def _cards() -> list[dict]:
    fs = lib.host().fs
    if not fs.exists(ENTRIES):
        return []
    cards: list[dict] = []
    for path in sorted(fs.list_dir(ENTRIES)):
        if path.suffix == ".md" and ID_RE.match(path.stem):
            cards.append(_parse_card(path))
    return cards


def _card(id_value: str) -> dict:
    for card in _cards():
        if card["name"] == id_value:
            return card
    raise lib.UsageError(f"identity: no identity {id_value!r}")


def _lease_entries() -> list[dict]:
    fs = lib.host().fs
    if not fs.exists(LEASES):
        return []
    entries: list[dict] = []
    for path in sorted(fs.list_dir(LEASES)):
        if path.suffix != ".md" or not LEASE_RE.match(path.stem):
            continue
        fields, body = lib.parse_markdown(fs.read_text(path))
        entries.append({"path": path, "name": path.stem, "fm": fields, "body": body, "h1": lib.first_h1(body)})
    return entries


def _lease(value: str) -> dict:
    for entry in _lease_entries():
        if entry["name"] == value:
            return entry
    raise lib.UsageError(f"identity: no lease {value!r}")


def _lease_type(fm: dict) -> str:
    has_from = bool(fm.get("from"))
    has_to = bool(fm.get("to"))
    if not has_from and has_to:
        return "assume"
    if has_from and not has_to:
        return "release"
    if has_from and has_to:
        return "takeover"
    return "invalid"


def _latest_by_identity(entries: list[dict]) -> dict[str, dict]:
    latest: dict[str, dict] = {}
    for entry in entries:
        identity = entry["fm"].get("identity")
        if not identity:
            continue
        current = latest.get(identity)
        key = (entry["fm"].get("at", ""), entry["name"])
        if current is None or key > (current["fm"].get("at", ""), current["name"]):
            latest[identity] = entry
    return latest


def _active_leases(entries: list[dict]) -> dict[str, dict]:
    return {identity: entry for identity, entry in _latest_by_identity(entries).items() if entry["fm"].get("to")}


def _session_bound(session: str, entries: list[dict]) -> bool:
    return any(entry["fm"].get("to") == session for entry in _active_leases(entries).values())


def _latest_lease(identity: str) -> dict | None:
    return _latest_by_identity(_lease_entries()).get(identity)


def _lease_text(identity: str, from_session: str | None, to_session: str | None, succession: str | None, reason: str | None) -> str:
    value = lib.new_id("LSE", int(lib.load_config()["ids"]["prefix_length"]), LEASES)
    lib.host().fs.mkdir(LEASES)
    values = {
        "id": value,
        "at": lib.host().clock.now_local(precise=True),
        "identity": identity,
        "from": from_session,
        "to": to_session,
        "succession": succession,
        "reason": reason,
    }
    fields: dict[str, object] = {}
    for field in load_lease_schema():
        if field.name not in values:
            raise lib.UsageError(f"identity/lease.toml: field {field.name!r} has no writer")
        fields[field.name] = values[field.name]
    body = f"# Lease — {identity}\n"
    lib.host().fs.write_text_atomic(LEASES / f"{value}.md", lib.render_markdown(fields, body))
    return value


def _history_days(config: dict) -> int:
    value = config.get("tools", {}).get("identity", {}).get("history_days", 30)
    try:
        days = int(value)
    except (TypeError, ValueError):
        return 30
    return days if days > 0 else 30


def _render_current(cards: list[dict], entries: list[dict]) -> str:
    active = _active_leases(entries)
    display = {card["name"]: card["h1"] for card in cards}
    lines = [
        "# Current",
        f"Generated by `{lib.root_command(lib.load_config())} identity fold` at {lib.host().clock.now_local()}; do not edit.",
        "",
    ]
    if active:
        lines.append("## Active leases")
        for identity in sorted(active):
            entry = active[identity]
            lines.append(
                f"- [active] {identity} — {display.get(identity, identity)} · "
                f"{entry['fm']['to']} · since {_age_from_at(entry['fm'].get('at'))}"
            )
        lines.append("")
    active_count = len(active)
    dormant_count = max(0, len(cards) - active_count)
    lines.append("## Counts")
    lines.append(f"Active {active_count}")
    lines.append(f"Dormant {dormant_count}")
    return "\n".join(lines).rstrip() + "\n"


def _age_from_at(value: str | None) -> str:
    if not value:
        return "?"
    try:
        when = datetime.fromisoformat(value)
    except ValueError:
        return "?"
    seconds = (lib.host().clock.now_utc() - when).total_seconds()
    if seconds < 60:
        return "just now"
    if seconds < 3600:
        return f"{int(seconds // 60)}m"
    if seconds < 86400:
        return f"{int(seconds // 3600)}h"
    return f"{int(seconds // 86400)}d"


def _date_of_at(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value).astimezone().date().isoformat()
    except ValueError:
        return None


def _render_history(entries: list[dict], days: int, show_all: bool = False) -> str:
    cards = {card["name"]: card["h1"] for card in _cards()}
    ordered = sorted(entries, key=lambda entry: (entry["fm"].get("at", ""), entry["name"]), reverse=True)
    visible: list[dict] = []
    for entry in ordered:
        date = _date_of_at(entry["fm"].get("at"))
        if date is None:
            continue
        age = (lib.host().clock.today() - datetime.strptime(date, "%Y-%m-%d").date()).days
        if show_all or 0 <= age < days:
            visible.append(entry)
    counts = {"assume": 0, "release": 0, "takeover": 0, "invalid": 0}
    for entry in entries:
        counts[_lease_type(entry["fm"])] = counts.get(_lease_type(entry["fm"]), 0) + 1
    lines = [
        "# History",
        f"Generated by `{lib.root_command(lib.load_config())} identity fold` at {lib.host().clock.now_local()}; do not edit.",
    ]
    if show_all:
        lines.append("All lease transfers.")
    else:
        lines.extend([f"Window: last {days} days.", f"{len(visible)} shown; {len(entries)} transfers total."])
    lines.append("")
    if visible:
        lines.append("## Leases")
        for entry in visible:
            fm = entry["fm"]
            identity = fm["identity"]
            display = cards.get(identity, identity)
            kind = _lease_type(fm)
            if kind == "assume":
                detail = f"{fm['to']} · {_age_from_at(fm.get('at'))}"
            elif kind == "release":
                detail = f"{fm['from']} → — · {_age_from_at(fm.get('at'))}"
            else:
                detail = f"{fm['from']} → {fm['to']} · {_age_from_at(fm.get('at'))}"
            lines.append(f"- [{kind}] {entry['name']} — {display} · {detail}")
        lines.append("")
    lines.append("## Counts")
    lines.append(f"Assumes {counts['assume']}")
    lines.append(f"Releases {counts['release']}")
    lines.append(f"Takeovers {counts['takeover']}")
    return "\n".join(lines).rstrip() + "\n"


def _fold(config: dict) -> None:
    fs = lib.host().fs
    fs.mkdir(IDENTITY_DIR)
    cards = _cards()
    entries = _lease_entries()
    fs.write_text_atomic(CURRENT, _render_current(cards, entries))
    fs.write_text_atomic(HISTORY, _render_history(entries, _history_days(config)))


def _card_problems(card: dict, kind: Kind) -> list[str]:
    where = card["path"].name
    problems: list[str] = []
    fm = card["fm"]
    body = card["body"]
    if not ID_RE.match(card["name"]):
        problems.append(f"{where}: ID-1 filename is not a PER ID")
    elif ID_RE.match(card["name"]).group("prefix") != kind.prefix:
        problems.append(f"{where}: ID-1 ID prefix does not match kind {kind.name}")
    if set(fm) != {"kind"} or fm.get("kind") != kind.name:
        problems.append(f"{where}: SHAPE-1 frontmatter must be exactly kind: {kind.name}")
    h1s = [line for line in body.splitlines() if line.startswith("# ")]
    if len(h1s) != 1 or not card["h1"]:
        problems.append(f"{where}: SHAPE-2 exactly one non-empty H1 is required")
    h2s = [line[3:].strip() for line in body.splitlines() if line.startswith("## ")]
    expected_sections = [section.name for section in kind.sections]
    if h2s != expected_sections:
        problems.append(f"{where}: SHAPE-3 sections must be {expected_sections}")
    lines = body.splitlines()
    h1_index = next((index for index, line in enumerate(lines) if line.startswith("# ")), None)
    if h1_index is not None:
        first_h2 = next((index for index, line in enumerate(lines) if line.startswith("## ")), len(lines))
        gloss = [line.strip() for line in lines[h1_index + 1 : first_h2] if line.strip()]
        if gloss and not kind.gloss:
            problems.append(f"{where}: SHAPE-3 kind {kind.name} does not allow a gloss")
        elif gloss and not (len(gloss) == 1 and gloss[0].startswith("*") and gloss[0].endswith("*") and len(gloss[0]) > 2):
            problems.append(f"{where}: SHAPE-3 between H1 and the first section only one optional italic gloss is allowed")
    if not lib.is_english(body):
        problems.append(f"{where}: LANG-1 the card is not English")
    if FILL in body:
        problems.append(f"{where}: SHAPE-3 the card still has a fill placeholder")
    if "\n|" in body or body.lstrip().startswith("|"):
        problems.append(f"{where}: SHAPE-3 the card must not contain a table")
    section_map = card["sections"]
    for section in kind.sections:
        text = section_map.get(section.name, "").strip()
        if not text:
            if section.required:
                problems.append(f"{where}: SHAPE-3 section {section.name!r} is empty")
            continue
        content = [line for line in text.splitlines() if line.strip()]
        if section.type == "paragraph":
            if any(line.lstrip().startswith("- ") for line in content):
                problems.append(f"{where}: SHAPE-3 {section.name} must be a paragraph")
        elif section.type in ("bullets", "recipient-bullets"):
            if not all(line.lstrip().startswith("- ") for line in content):
                problems.append(f"{where}: SHAPE-3 {section.name} must be bullets")
            if section.type == "recipient-bullets":
                for line in content:
                    if " — " not in line:
                        problems.append(f"{where}: SHAPE-3 every {section.name} item needs ' — <recipient>'")
    stamp = ID_RE.match(card["name"])
    if stamp:
        try:
            when = datetime.strptime(stamp.group("stamp"), "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
            if when > lib.host().clock.now_utc():
                problems.append(f"{where}: ID-1 ID time is in the future")
        except ValueError:
            problems.append(f"{where}: ID-1 ID time is invalid")
    return problems


def _lease_problems(entry: dict, cards: dict[str, dict], sessions: dict[str, str]) -> list[str]:
    where = entry["path"].name
    fm = entry["fm"]
    problems: list[str] = []
    fields = load_lease_schema()
    expected = [field.name for field in fields]
    if set(fm) != set(expected):
        problems.append(f"{where}: SHAPE-1 lease fields are not exact")
        return problems
    for field in fields:
        value = fm.get(field.name)
        if value is None:
            if field.required:
                problems.append(f"{where}: SHAPE-1 {field.name} is required")
            continue
        if field.type == "lease-id":
            if not LEASE_RE.match(str(value)):
                problems.append(f"{where}: ID-1 id is not an LSE ID")
            if value != entry["name"]:
                problems.append(f"{where}: ID-1 id must equal filename")
        elif field.type == "timestamp":
            try:
                at = datetime.fromisoformat(str(value))
                if at.tzinfo is None:
                    problems.append(f"{where}: SHAPE-1 at must carry an offset")
                elif at > lib.host().clock.now_utc():
                    problems.append(f"{where}: SHAPE-1 at is in the future")
            except ValueError:
                problems.append(f"{where}: SHAPE-1 at must be a local ISO timestamp")
        elif field.type == "identity":
            if not ID_RE.match(str(value)):
                problems.append(f"{where}: SHAPE-1 identity is not an identity ID")
            elif value not in cards:
                problems.append(f"{where}: REF-1 identity does not exist")
        elif field.type == "session":
            if not SESSION_RE.match(str(value)):
                problems.append(f"{where}: SHAPE-1 {field.name} is not a session")
            elif value not in sessions:
                problems.append(f"{where}: REF-1 session {value} is not in the workspace ledger")
        elif field.type == "succession":
            if not SUC_RE.match(str(value)):
                problems.append(f"{where}: SHAPE-1 succession is not a SUC ID")
        elif field.type == "text":
            if not str(value).strip():
                problems.append(f"{where}: SHAPE-1 {field.name} is empty")
    if not LEASE_RE.match(entry["name"]):
        problems.append(f"{where}: ID-1 filename is not an LSE ID")
    kind = _lease_type(fm)
    if kind == "assume":
        if fm.get("reason") is not None:
            problems.append(f"{where}: SHAPE-2 assume has a reason")
    elif kind == "release":
        if not fm.get("succession"):
            problems.append(f"{where}: SHAPE-2 release needs a succession")
        if fm.get("reason") is not None:
            problems.append(f"{where}: SHAPE-2 release has a reason")
    elif kind == "takeover":
        if not str(fm.get("reason") or "").strip():
            problems.append(f"{where}: SHAPE-2 takeover needs a reason")
        if fm.get("from") == fm.get("to"):
            problems.append(f"{where}: SHAPE-2 takeover needs two sessions")
    else:
        problems.append(f"{where}: SHAPE-2 lease must have exactly one endpoint or two distinct endpoints")
    expected_h1 = f"Lease — {fm.get('identity', '')}"
    if entry["h1"] != expected_h1:
        problems.append(f"{where}: SHAPE-2 H1 must read {expected_h1!r}")
    if "## " in entry["body"] or "\n|" in entry["body"]:
        problems.append(f"{where}: SHAPE-2 lease body must be the H1 only")
    if FILL in entry["body"]:
        problems.append(f"{where}: SHAPE-2 lease body has a fill placeholder")
    if not lib.is_english(entry["body"]):
        problems.append(f"{where}: LANG-1 lease is not English")
    return problems


def _lease_relations(entries: list[dict]) -> list[str]:
    problems: list[str] = []
    latest = _latest_by_identity(entries)
    sessions: dict[str, str] = {}
    for identity, entry in latest.items():
        session = entry["fm"].get("to")
        if not session:
            continue
        if session in sessions:
            problems.append(f"leases/{entry['name']}: SHAPE-3 session {session} holds {sessions[session]} and {identity}")
        sessions[session] = identity
    return problems


def problems(config: dict) -> list[str]:
    problems: list[str] = []
    fs = lib.host().fs
    if not fs.exists(IDENTITY_DIR):
        return ["identity: DECL-1 .agents/identity is missing"]
    try:
        kinds = load_kinds(config)
        kind = _kind(config, "persona")
    except lib.UsageError as exc:
        return [f"identity: {exc}"]
    cards: list[dict] = []
    card_map: dict[str, dict] = {}
    for card in _cards():
        cards.append(card)
        card_map[card["name"]] = card
        problems.extend(_card_problems(card, kind))
    entries = _lease_entries()
    sessions = lib.read_session_ledger()
    for entry in entries:
        problems.extend(_lease_problems(entry, card_map, sessions))
    problems.extend(_lease_relations(entries))
    expected_current = _render_current(cards, entries)
    expected_history = _render_history(entries, _history_days(config))
    for path, expected in ((CURRENT, expected_current), (HISTORY, expected_history)):
        if not fs.exists(path):
            problems.append(f"{path.name}: GEN-1 the view is missing; run identity fold")
        else:
            actual = fs.read_text(path)
            expected_lines = [line for line in expected.splitlines() if not line.startswith("Generated by `")]
            actual_lines = [line for line in actual.splitlines() if not line.startswith("Generated by `")]
            if expected_lines != actual_lines:
                problems.append(f"{path.name}: GEN-1 the view does not match a fresh run")
    return problems


def cmd_new(ctx, argv: list[str]) -> int:
    display = _flag(argv, "display", required=True)
    assert display is not None
    display = display.strip()
    if not display:
        raise lib.UsageError("identity new: --display must not be empty")
    kind = _kind(ctx.config, "persona")
    fs = lib.host().fs
    fs.mkdir(ENTRIES)
    value = lib.new_id(kind.prefix, int(ctx.config["ids"]["prefix_length"]), ENTRIES)
    fs.write_text_atomic(ENTRIES / f"{value}.md", _card_text(display, kind))
    _fold(ctx.config)
    print(value)
    return 0


def cmd_list(ctx, argv: list[str]) -> int:
    if argv:
        raise lib.UsageError("identity list: takes no arguments")
    entries = _lease_entries()
    latest = _latest_by_identity(entries)
    cards = _cards()
    if not cards:
        print("identity: no identities")
        return 0
    for card in sorted(cards, key=lambda item: item["name"]):
        entry = latest.get(card["name"])
        lease = "dormant"
        if entry is not None and entry["fm"].get("to"):
            lease = f"active: {entry['fm']['to']}"
        print(f"{card['name']}  {_created(card['name'])}  {card['h1']}  {lease}")
    return 0


def cmd_show(ctx, argv: list[str]) -> int:
    if len(argv) != 1:
        raise lib.UsageError("identity show: exactly one ID is required")
    card = _card(argv[0])
    entry = _latest_lease(card["name"])
    print(f"ID: {card['name']}")
    print(f"Created: {_created(card['name'])}")
    print(f"Display: {card['h1']}")
    print(f"Kind: {card['fm'].get('kind')}")
    if entry is None or not entry["fm"].get("to"):
        print("Lease: dormant")
    else:
        print(f"Lease: active: {entry['fm']['to']}")
    print(f"Latest succession: {entry['fm'].get('succession') if entry else 'none'}")
    print()
    print(card["body"])
    return 0


def _require_card_valid(ctx, identity: str) -> dict:
    card = _card(identity)
    kind = _kind(ctx.config, str(card["fm"].get("kind", "")))
    problems = _card_problems(card, kind)
    if problems:
        raise lib.Refused(f"identity: card {identity} is invalid; run identity check")
    return card


def cmd_assume(ctx, argv: list[str]) -> int:
    if len(argv) < 1:
        raise lib.UsageError("identity assume: an ID is required")
    identity = _first(argv)
    session = ctx.session
    if not session:
        raise lib.UsageError("identity: [host].session_env is not set")
    _require_card_valid(ctx, identity)
    entries = _lease_entries()
    if _session_bound(session, entries):
        raise lib.Refused("identity assume: the current session already holds an identity")
    latest = _latest_by_identity(entries).get(identity)
    if latest is not None and latest["fm"].get("to"):
        raise lib.Refused("identity assume: the identity is active; use takeover")
    succession = _flag(argv, "succession", required=False)
    if latest is not None and latest["fm"].get("to") is None:
        required = latest["fm"].get("succession")
        if not succession:
            raise lib.Refused("identity assume: a former release requires its succession")
        if succession != required:
            raise lib.Refused("identity assume: succession does not match the latest release")
    elif succession and not SUC_RE.match(succession):
        raise lib.UsageError("identity assume: --succession must be a SUC ID")
    _lease_text(identity, None, session, succession, None)
    _fold(ctx.config)
    print(f"identity: assumed {identity} as {session}")
    return 0


def cmd_release(ctx, argv: list[str]) -> int:
    if not argv:
        raise lib.UsageError("identity release: an ID is required")
    identity = _first(argv)
    session = ctx.session
    if not session:
        raise lib.UsageError("identity: [host].session_env is not set")
    _require_card_valid(ctx, identity)
    latest = _latest_lease(identity)
    if latest is None or not latest["fm"].get("to"):
        raise lib.Refused("identity release: the identity is not active")
    if latest["fm"].get("to") != session:
        raise lib.Refused("identity release: the current session is not the holder")
    succession = _flag(argv, "succession", required=True)
    assert succession is not None
    if not SUC_RE.match(succession):
        raise lib.UsageError("identity release: --succession must be a SUC ID")
    _lease_text(identity, session, None, succession, None)
    _fold(ctx.config)
    print(f"identity: released {identity}")
    return 0


def cmd_takeover(ctx, argv: list[str]) -> int:
    if not argv:
        raise lib.UsageError("identity takeover: an ID is required")
    identity = _first(argv)
    session = ctx.session
    if not session:
        raise lib.UsageError("identity: [host].session_env is not set")
    _require_card_valid(ctx, identity)
    entries = _lease_entries()
    if _session_bound(session, entries):
        raise lib.Refused("identity takeover: the current session already holds an identity")
    latest = _latest_by_identity(entries).get(identity)
    if latest is None or not latest["fm"].get("to"):
        raise lib.Refused("identity takeover: the identity is dormant; use assume")
    if latest["fm"].get("to") == session:
        raise lib.Refused("identity takeover: the current session already holds it")
    reason = _flag(argv, "reason", required=True)
    assert reason is not None
    reason = reason.strip()
    if not reason:
        raise lib.UsageError("identity takeover: --reason must not be empty")
    succession = _flag(argv, "succession", required=False)
    if succession and not SUC_RE.match(succession):
        raise lib.UsageError("identity takeover: --succession must be a SUC ID")
    _lease_text(identity, latest["fm"]["to"], session, succession, reason)
    _fold(ctx.config)
    print(f"identity: took over {identity}")
    return 0


def cmd_history(ctx, argv: list[str]) -> int:
    if len(argv) != 1:
        raise lib.UsageError("identity history: exactly one ID is required")
    identity = argv[0]
    _card(identity)
    rows = [entry for entry in _lease_entries() if entry["fm"].get("identity") == identity]
    if not rows:
        print("identity: no lease entries")
        return 0
    for entry in sorted(rows, key=lambda value: (value["fm"].get("at", ""), value["name"])):
        fm = entry["fm"]
        print(f"{entry['name']}  {_lease_type(fm)}  {fm.get('from') or '—'} -> {fm.get('to') or '—'}  {fm.get('succession') or '—'}  {fm.get('reason') or '—'}")
    return 0


def cmd_fold(ctx, argv: list[str]) -> int:
    if argv:
        raise lib.UsageError("identity fold: takes no arguments")
    _fold(ctx.config)
    print("identity: fold written")
    return 0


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
    if view == "history" and (all_rows or days_value is not None):
        if all_rows:
            print(_render_history(_lease_entries(), _history_days(ctx.config), show_all=True), end="")
            return 0
        try:
            days = int(days_value or "")
        except ValueError as exc:
            raise lib.UsageError("identity read: --days must be a positive integer") from exc
        if days <= 0:
            raise lib.UsageError("identity read: --days must be a positive integer")
        print(_render_history(_lease_entries(), days), end="")
        return 0
    path = CURRENT if view == "current" else HISTORY
    if not lib.host().fs.exists(path):
        raise lib.UsageError(f"identity read: {path.name} is missing; run identity fold")
    sys.stdout.write(lib.host().fs.read_text(path))
    return 0


def cmd_check(ctx, argv: list[str]) -> int:
    if argv:
        raise lib.UsageError("identity check: takes no arguments")
    problems = globals()["problems"](ctx.config)
    for problem in problems:
        print(problem)
    print(f"identity check: {len(problems)} problem(s)")
    return 1 if problems else 0


def check(ctx) -> list[str]:
    return problems(ctx.config)


HANDLERS = {
    ("new",): cmd_new,
    ("list",): cmd_list,
    ("show",): cmd_show,
    ("assume",): cmd_assume,
    ("release",): cmd_release,
    ("takeover",): cmd_takeover,
    ("history",): cmd_history,
    ("fold",): cmd_fold,
    ("read",): cmd_read,
    ("check",): cmd_check,
}
