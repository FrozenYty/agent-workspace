"""Tenure events: append-only office events and their replay."""

from __future__ import annotations

import sys
sys.dont_write_bytecode = True
import tomllib
from dataclasses import dataclass

import lib

from identity_common import (
    FILL,
    HANDOFF_RE,
    ROLE_RE,
    TENURE_RE,
    protocol_path,
    tenures_dir,
)

EVENTS = ("assume", "offer", "accept", "withdraw", "release", "recover")
FIELD_ORDER = (
    "id",
    "role",
    "event",
    "generation",
    "from",
    "to",
    "offer",
    "handoff",
    "written_by",
    "synthesis",
    "reason",
    "forced",
    "at",
)
ENCODED_FIELDS = ("from", "to", "written_by", "synthesis", "reason")
BLOCK_MARKERS = ("|", "|-", "|+", ">", ">-", ">+")


@dataclass(frozen=True)
class TenureField:
    name: str
    type: str
    required: bool
    summary: str


def load_schema(ctx) -> list[TenureField]:
    with protocol_path(ctx).open("rb") as handle:
        data = tomllib.load(handle)
    if data.get("schema") != 1:
        raise lib.UsageError("identity/protocol.toml: schema must be 1")
    raw_fields = data.get("fields")
    if not isinstance(raw_fields, list) or not raw_fields:
        raise lib.UsageError("identity/protocol.toml: fields must be a non-empty list")
    fields: list[TenureField] = []
    names: list[str] = []
    for entry in raw_fields:
        name = entry.get("name")
        field_type = entry.get("type")
        if not name or name in names:
            raise lib.UsageError("identity/protocol.toml: field names must be non-empty and unique")
        if not entry.get("summary"):
            raise lib.UsageError(f"identity/protocol.toml: field {name} needs a summary")
        names.append(name)
        fields.append(
            TenureField(
                name=name,
                type=field_type,
                required=bool(entry.get("required", True)),
                summary=entry["summary"],
            )
        )
    if tuple(names) != FIELD_ORDER:
        raise lib.UsageError("identity/protocol.toml: fields must use the canonical tenure order")
    return fields


def encode_text(value: str) -> str:
    """Encode one frontmatter text value so lib.parse_markdown returns it unchanged."""
    if "\n" in value or "\r" in value:
        raise lib.UsageError("identity: tenure text must be a single line")
    quotes = value[:1] in ('"', "'") and value[-1:] == value[:1]
    if (
        value != ""
        and value == value.strip()
        and value not in ("null", "~")
        and value not in BLOCK_MARKERS
        and not quotes
    ):
        return value
    quote = "'" if value.startswith('"') and value.endswith('"') else '"'
    return f"{quote}{value}{quote}"


def scan_events(ctx) -> tuple[list[dict], list[str]]:
    fs = ctx.host.fs
    directory = tenures_dir(ctx)
    if not fs.exists(directory):
        return [], []
    result: list[dict] = []
    problems: list[str] = []
    for path in sorted(fs.list_dir(directory)):
        if path.suffix != ".md":
            problems.append(f"{path.name}: PLACE-1 tenures directory holds only TEN Markdown events")
            continue
        if not TENURE_RE.match(path.stem):
            problems.append(f"{path.name}: PLACE-1 tenure events must use a TEN ID as the filename")
            continue
        try:
            fields, body = lib.parse_markdown(fs.read_text(path))
            result.append(
                {
                    "path": path,
                    "name": path.stem,
                    "fm": fields,
                    "body": body,
                    "h1": lib.first_h1(body) or "",
                }
            )
        except lib.WorkspaceError as exc:
            problems.append(f"{path.name}: PARSE-1 {exc}")
    return result, problems


def events(ctx) -> list[dict]:
    result, _ = scan_events(ctx)
    return result


def _text_problem(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def integer_value(value) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip())
    return None


def boolean_value(value) -> bool | None:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        if value.strip().lower() == "true":
            return True
        if value.strip().lower() == "false":
            return False
    return None


def record_problems(ctx, record: dict, cards: dict[str, dict], sessions: dict[str, str]) -> list[str]:
    where = record["path"].name
    fm = record["fm"]
    result: list[str] = []
    expected = [field.name for field in load_schema(ctx)]
    if set(fm) != set(expected):
        result.append(f"{where}: SHAPE-1 tenure fields are not exact")
        return result
    if list(fm) != expected:
        result.append(f"{where}: SHAPE-1 tenure fields must use the canonical order")
    if fm.get("id") != record["name"] or not TENURE_RE.match(str(fm.get("id") or "")):
        result.append(f"{where}: ID-1 id must be a TEN ID equal to the filename")
    role = str(fm.get("role") or "")
    if not ROLE_RE.match(role):
        result.append(f"{where}: SHAPE-1 role is not a PER ID")
    elif role not in cards:
        result.append(f"{where}: REF-1 role {role} does not exist")
    event = fm.get("event")
    if event not in EVENTS:
        result.append(f"{where}: SHAPE-1 event must be one of {list(EVENTS)}")
        return result
    generation = integer_value(fm.get("generation"))
    if generation is None or generation <= 0:
        result.append(f"{where}: SHAPE-1 generation must be a positive integer")
    for field_name in ("from", "to", "written_by"):
        value = fm.get(field_name)
        if value is None:
            if field_name == "written_by":
                result.append(f"{where}: SHAPE-1 written_by is required")
            continue
        if not isinstance(value, str) or not value:
            result.append(f"{where}: SHAPE-1 {field_name} must be a non-empty session")
        elif "\n" in value or "\r" in value:
            result.append(f"{where}: SHAPE-1 {field_name} must be a single-line session")
        elif value not in sessions:
            result.append(
                f"{where}: REF-1 session {value} is not in the workspace session registry"
            )
    offer = fm.get("offer")
    if offer is not None and not TENURE_RE.match(str(offer)):
        result.append(f"{where}: SHAPE-1 offer is not a TEN ID")
    handoff = fm.get("handoff")
    if handoff is not None and not HANDOFF_RE.match(str(handoff)):
        result.append(f"{where}: SHAPE-1 handoff is not an HND ID")
    for field_name in ("synthesis", "reason"):
        value = fm.get(field_name)
        if value is not None and not _text_problem(value):
            result.append(f"{where}: SHAPE-1 {field_name} must be null or non-empty text")
    forced_value = boolean_value(fm.get("forced"))
    if forced_value is None:
        result.append(f"{where}: SHAPE-1 forced must be a boolean")
    at_value = fm.get("at")
    try:
        at = lib.parse_stamp(str(at_value))
    except lib.UsageError:
        result.append(f"{where}: SHAPE-1 at must be an RFC 3339 timestamp with an offset")
    else:
        if at > ctx.now_utc():
            result.append(f"{where}: SHAPE-1 at is in the future")

    from_session = fm.get("from")
    to_session = fm.get("to")
    written_by = fm.get("written_by")
    if event == "assume":
        if from_session is not None or to_session is None:
            result.append(f"{where}: SHAPE-2 assume needs from=null and a to session")
        if offer is not None or handoff is not None or fm.get("synthesis") is not None or fm.get("reason") is not None:
            result.append(f"{where}: SHAPE-2 assume only carries from=null, to and written_by")
        if forced_value is not False:
            result.append(f"{where}: SHAPE-2 assume forced must be false")
        if written_by != to_session:
            result.append(f"{where}: SHAPE-2 assume written_by must equal to")
    elif event == "offer":
        if from_session is None or to_session is not None:
            result.append(f"{where}: SHAPE-2 offer needs a from session and to=null")
        if handoff is None:
            result.append(f"{where}: SHAPE-2 offer needs a handoff HND ID")
        if offer is not None or fm.get("synthesis") is not None or fm.get("reason") is not None:
            result.append(f"{where}: SHAPE-2 offer only carries from, handoff and written_by")
        if forced_value is not False:
            result.append(f"{where}: SHAPE-2 offer forced must be false")
        if written_by != from_session:
            result.append(f"{where}: SHAPE-2 offer written_by must equal from")
    elif event == "accept":
        if from_session is None or to_session is None or offer is None:
            result.append(f"{where}: SHAPE-2 accept needs from, to and offer")
        if from_session is not None and from_session == to_session:
            result.append(f"{where}: SHAPE-2 accept needs two different sessions")
        if handoff is not None or fm.get("reason") is not None:
            result.append(f"{where}: SHAPE-2 accept only carries from, to, offer and synthesis")
        if not _text_problem(fm.get("synthesis")):
            result.append(f"{where}: SHAPE-2 accept needs a synthesis")
        if forced_value is not False:
            result.append(f"{where}: SHAPE-2 accept forced must be false")
        if written_by != to_session:
            result.append(f"{where}: SHAPE-2 accept written_by must equal to")
    elif event == "withdraw":
        if from_session is None or to_session is not None or offer is None:
            result.append(f"{where}: SHAPE-2 withdraw needs from, to=null and offer")
        if handoff is not None or fm.get("synthesis") is not None:
            result.append(f"{where}: SHAPE-2 withdraw only carries from, offer and reason")
        if not _text_problem(fm.get("reason")):
            result.append(f"{where}: SHAPE-2 withdraw needs a reason")
        if forced_value is not False:
            result.append(f"{where}: SHAPE-2 withdraw forced must be false")
        if written_by != from_session:
            result.append(f"{where}: SHAPE-2 withdraw written_by must equal from")
    elif event == "release":
        if from_session is None or to_session is not None:
            result.append(f"{where}: SHAPE-2 release needs from and to=null")
        if offer is not None or handoff is not None or fm.get("synthesis") is not None:
            result.append(f"{where}: SHAPE-2 release only carries from and reason")
        if not _text_problem(fm.get("reason")):
            result.append(f"{where}: SHAPE-2 release needs a reason")
        if forced_value is not False:
            result.append(f"{where}: SHAPE-2 release forced must be false")
        if written_by != from_session:
            result.append(f"{where}: SHAPE-2 release written_by must equal from")
    elif event == "recover":
        if from_session is None or to_session is None:
            result.append(f"{where}: SHAPE-2 recover needs from and to")
        if from_session is not None and from_session == to_session:
            result.append(f"{where}: SHAPE-2 recover needs two different sessions")
        if offer is not None or handoff is not None or fm.get("synthesis") is not None:
            result.append(f"{where}: SHAPE-2 recover only carries from, to and reason")
        if not _text_problem(fm.get("reason")):
            result.append(f"{where}: SHAPE-2 recover needs a reason")
        if forced_value is not True:
            result.append(f"{where}: SHAPE-2 recover forced must be true")
        if written_by != to_session:
            result.append(f"{where}: SHAPE-2 recover written_by must equal to")

    expected_h1 = f"Tenure — {event} — {role}"
    if record["h1"] != expected_h1:
        result.append(f"{where}: SHAPE-2 H1 must read {expected_h1!r}")
    if record["body"].strip() != f"# {expected_h1}":
        result.append(f"{where}: SHAPE-2 tenure body must be the H1 only")
    if FILL in record["body"]:
        result.append(f"{where}: SHAPE-2 tenure body has a fill placeholder")
    if not lib.is_english(record["body"]):
        result.append(f"{where}: LANG-1 tenure event is not English")
    return result


def replay(events: list[dict], cards: list[dict]) -> tuple[dict[str, dict], list[str]]:
    """Replay all TEN events in TEN ID order into role state."""
    state: dict[str, dict] = {}
    for card in sorted(cards, key=lambda item: item["name"]):
        state[card["name"]] = {
            "state": "vacant",
            "holder": None,
            "generation": 0,
            "effective": None,
            "open_offer": None,
            "handoff": None,
        }
    held: dict[str, str] = {}
    problems: list[str] = []

    def fail(where: str, code: str, message: str) -> None:
        problems.append(f"{where}: {code} {message}")

    for record in sorted(events, key=lambda item: item["name"]):
        where = record["path"].name
        fm = record["fm"]
        role = fm.get("role")
        event = fm.get("event")
        if role not in state:
            fail(where, "REF-1", f"role {role!r} does not exist")
            continue
        st = state[role]
        holder = st["holder"]
        open_offer = st["open_offer"]
        generation = integer_value(fm.get("generation"))
        from_session = fm.get("from")
        to_session = fm.get("to")
        actor = fm.get("written_by")
        next_generation = st["generation"] + 1

        def close_offer_check(expect_generation: int | None) -> bool:
            if open_offer is None:
                fail(where, "BEHAVE-1", f"{event} needs an open offer")
                return False
            ok = True
            if fm.get("offer") != open_offer["name"]:
                fail(where, "BEHAVE-1", f"{event} offer does not name the open offer")
                ok = False
            if generation != expect_generation:
                fail(where, "BEHAVE-1", f"{event} generation must be {expect_generation}")
                ok = False
            return ok

        if event == "assume":
            if holder is not None or open_offer is not None:
                fail(where, "BEHAVE-1", "assume requires a vacant role")
                continue
            if actor != to_session or from_session is not None:
                fail(where, "BEHAVE-1", "assume requires from=null and actor=to")
                continue
            if to_session in held:
                fail(where, "BEHAVE-1", f"session {to_session} already holds a role")
                continue
            if generation != next_generation:
                fail(where, "BEHAVE-1", f"assume generation must be {next_generation}")
                continue
            st["holder"] = to_session
            st["generation"] = generation
            st["effective"] = record
            st["handoff"] = None
            st["state"] = "active"
            held[to_session] = role
        elif event == "offer":
            if holder is None or open_offer is not None:
                fail(where, "BEHAVE-1", "offer requires an active role with no open offer")
                continue
            if actor != holder or from_session != holder or to_session is not None:
                fail(where, "BEHAVE-1", "offer requires actor=holder, from=holder and to=null")
                continue
            if fm.get("handoff") is None:
                fail(where, "BEHAVE-1", "offer requires a handoff")
                continue
            if generation != next_generation:
                fail(where, "BEHAVE-1", f"offer generation must be {next_generation}")
                continue
            st["open_offer"] = record
            st["state"] = "offered"
        elif event == "accept":
            if holder is None or open_offer is None:
                fail(where, "BEHAVE-1", "accept requires an open offer")
                continue
            if not close_offer_check(integer_value(open_offer["fm"].get("generation"))):
                continue
            if actor != to_session or from_session != holder:
                fail(where, "BEHAVE-1", "accept requires actor=to and from=holder")
                continue
            if to_session == holder or to_session in held:
                fail(where, "BEHAVE-1", f"accept actor {to_session} is not an unbound non-holder")
                continue
            if not _text_problem(fm.get("synthesis")):
                fail(where, "BEHAVE-1", "accept requires a synthesis")
                continue
            previous_offer = open_offer
            del held[holder]
            held[to_session] = role
            st["holder"] = to_session
            st["generation"] = generation
            st["effective"] = record
            st["handoff"] = previous_offer["fm"].get("handoff")
            st["open_offer"] = None
            st["state"] = "active"
        elif event == "withdraw":
            if holder is None or open_offer is None:
                fail(where, "BEHAVE-1", "withdraw requires an open offer")
                continue
            if not close_offer_check(integer_value(open_offer["fm"].get("generation"))):
                continue
            if actor != holder or from_session != holder or to_session is not None:
                fail(where, "BEHAVE-1", "withdraw requires actor=holder, from=holder and to=null")
                continue
            if not _text_problem(fm.get("reason")):
                fail(where, "BEHAVE-1", "withdraw requires a reason")
                continue
            st["open_offer"] = None
            st["state"] = "active"
        elif event == "release":
            if holder is None or open_offer is not None:
                fail(where, "BEHAVE-1", "release requires an active role with no open offer")
                continue
            if actor != holder or from_session != holder or to_session is not None:
                fail(where, "BEHAVE-1", "release requires actor=holder, from=holder and to=null")
                continue
            if generation != next_generation:
                fail(where, "BEHAVE-1", f"release generation must be {next_generation}")
                continue
            if not _text_problem(fm.get("reason")):
                fail(where, "BEHAVE-1", "release requires a reason")
                continue
            del held[holder]
            st["holder"] = None
            st["generation"] = generation
            st["effective"] = record
            st["handoff"] = None
            st["open_offer"] = None
            st["state"] = "vacant"
        elif event == "recover":
            if holder is None or open_offer is not None:
                fail(where, "BEHAVE-1", "recover requires an active role with no open offer")
                continue
            if actor != to_session or from_session != holder:
                fail(where, "BEHAVE-1", "recover requires actor=to and from=holder")
                continue
            if to_session == holder or to_session in held:
                fail(where, "BEHAVE-1", f"recover actor {to_session} is not an unbound non-holder")
                continue
            if generation != next_generation:
                fail(where, "BEHAVE-1", f"recover generation must be {next_generation}")
                continue
            if boolean_value(fm.get("forced")) is not True or not _text_problem(fm.get("reason")):
                fail(where, "BEHAVE-1", "recover requires forced=true and a reason")
                continue
            del held[holder]
            held[to_session] = role
            st["holder"] = to_session
            st["generation"] = generation
            st["effective"] = record
            st["handoff"] = None
            st["open_offer"] = None
            st["state"] = "active"
        else:
            fail(where, "BEHAVE-1", f"unknown event {event!r}")
    return state, problems


def role_for_session(state: dict[str, dict], session: str | None) -> str | None:
    if not session:
        return None
    for role, info in sorted(state.items()):
        if info["holder"] == session:
            return role
    return None


def prepare_event(
    ctx,
    *,
    role: str,
    event: str,
    generation: int,
    from_session: str | None,
    to_session: str | None,
    offer: str | None,
    handoff: str | None,
    written_by: str,
    synthesis: str | None = None,
    reason: str | None = None,
    forced: bool = False,
) -> tuple[str, dict]:
    """Build a new TEN record in memory without writing it."""
    schema = load_schema(ctx)
    directory = tenures_dir(ctx)
    value = ctx.new_id("TEN", int(ctx.config["ids"]["prefix_length"]), directory)
    values: dict[str, object] = {
        "id": value,
        "role": role,
        "event": event,
        "generation": generation,
        "from": from_session,
        "to": to_session,
        "offer": offer,
        "handoff": handoff,
        "written_by": written_by,
        "synthesis": synthesis,
        "reason": reason,
        "forced": "true" if forced else "false",
        "at": ctx.now_stamp(),
    }
    fields: dict[str, object] = {}
    for field in schema:
        if field.name not in values:
            raise lib.UsageError(f"identity/protocol.toml: field {field.name!r} has no writer")
        fields[field.name] = values[field.name]
    body = f"# Tenure — {event} — {role}\n"
    record = {
        "path": directory / f"{value}.md",
        "name": value,
        "fm": fields,
        "body": body,
        "h1": lib.first_h1(body) or "",
    }
    return value, record


def write_event(ctx, record: dict) -> None:
    fs = ctx.host.fs
    fs.mkdir(tenures_dir(ctx))
    fs.write_text_atomic(record["path"], render_event(record))


def render_event(record: dict) -> str:
    fields: dict[str, object] = {}
    for key, value in record["fm"].items():
        if key in ENCODED_FIELDS and isinstance(value, str):
            fields[key] = encode_text(value)
        else:
            fields[key] = value
    return lib.render_markdown(fields, record["body"])
