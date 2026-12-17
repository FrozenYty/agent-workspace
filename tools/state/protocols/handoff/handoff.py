"""Handoff protocol: an independent continuation checkpoint."""

from __future__ import annotations

import sys
sys.dont_write_bytecode = True
from pathlib import Path

import eventlog
import lib

PROTOCOL = "handoff"
PREFIX = "HND"
TITLE_PREFIX = "Handoff — "
SECTIONS = ["Why now", "Where it stands", "Next", "Will bite", "Evidence"]
EVENTS = "Events"
EVENT_VERBS = ("acknowledge", "retire")
PLACEHOLDER = {
    "Why now": "why this session stops",
    "Where it stands": "one paragraph of current truth",
    "Next": "the first concrete step for the successor",
    "Will bite": "known risks, traps, unverified assumptions",
    "Evidence": "what the successor can inspect",
}


def load(path: Path, fields: dict, body: str) -> dict:
    return {
        "path": path,
        "fm": fields,
        "body": body,
        "h1": lib.first_h1(body),
        "sections": lib.sections(body),
    }


def _scaffold(title: str) -> str:
    lines = [f"# Handoff — {title}", ""]
    for section in SECTIONS:
        lines.append(f"## {section}")
        lines.append(f"<!-- fill: {PLACEHOLDER[section]} -->")
        lines.append("")
    lines.append(f"## {EVENTS}")
    lines.append(eventlog.MARKER)
    lines.append("")
    return "\n".join(lines)


def _title_only(argv: list[str]) -> str:
    title: str | None = None
    index = 0
    while index < len(argv):
        value = argv[index]
        if value == "--title":
            if index + 1 >= len(argv):
                raise lib.UsageError("handoff new: --title needs a value")
            title = argv[index + 1]
            index += 2
        elif value.startswith("--"):
            raise lib.UsageError(f"handoff new: unknown option {value!r}")
        else:
            raise lib.UsageError("handoff new: a task argument is not accepted; a handoff is independent of tasks")
    if title is None:
        raise lib.UsageError("handoff new: --title is required")
    title = " ".join(title.split())
    if not title:
        raise lib.UsageError("handoff new: --title must not be empty")
    return title


def _retire_args(argv: list[str]) -> tuple[str, str]:
    ident: str | None = None
    reason: str | None = None
    index = 0
    while index < len(argv):
        value = argv[index]
        if value == "--reason":
            if reason is not None:
                raise lib.UsageError("handoff retire: --reason is given twice")
            if index + 1 >= len(argv):
                raise lib.UsageError("handoff retire: --reason needs a value")
            reason = argv[index + 1]
            if reason.startswith("--"):
                raise lib.UsageError("handoff retire: --reason needs a value")
            index += 2
        elif value.startswith("--"):
            raise lib.UsageError(f"handoff retire: unknown option {value!r}")
        elif ident is None:
            ident = value
            index += 1
        else:
            raise lib.UsageError("handoff retire: exactly one handoff ID is required")
    if ident is None:
        raise lib.UsageError("handoff retire: exactly one handoff ID is required")
    if reason is None:
        raise lib.UsageError("handoff retire: --reason is required")
    reason = " ".join(reason.split())
    if not reason:
        raise lib.UsageError("handoff retire: --reason must not be empty")
    return ident, reason


def _event_log(record: dict) -> list[dict]:
    return eventlog.rows(record, EVENTS, strict=True)


def _append(record: dict, at: str, session: str, verb: str, text: str | None = None) -> None:
    eventlog.append(record, at=at, session=session, verb=verb, text=text, section=EVENTS)


def handle(engine, verb: str, argv: list[str]) -> list[dict]:
    session = engine.require_session()

    if verb == "new":
        title = _title_only(argv)
        value = lib.new_id(PREFIX, int(engine.config["ids"]["prefix_length"]), _entries())
        fields = {
            "protocol": PROTOCOL,
            "id": value,
            "state": "pending",
            "written_by": session,
            "resolved_at": None,
        }
        record = {"path": _entries() / f"{value}.md", "fm": fields, "body": _scaffold(title)}
        engine.save(record)
        print(value)
        return []

    if verb == "acknowledge":
        if len(argv) != 1 or argv[0].startswith("--"):
            raise lib.UsageError("handoff acknowledge: exactly one handoff ID is required")
        value = argv[0]
        reason: str | None = None
    elif verb == "retire":
        value, reason = _retire_args(argv)
    else:
        raise lib.UsageError(f"handoff: unknown command {verb!r}")

    record = engine.find(PROTOCOL, value)
    state = record["fm"].get("state")
    rows = _event_log(record)

    if verb == "acknowledge":
        if state == "retired":
            raise lib.Refused("handoff acknowledge: the handoff is retired")
        if state not in ("pending", "acknowledged"):
            raise lib.Refused("handoff acknowledge: the handoff is not current")
        if session == record["fm"].get("written_by"):
            raise lib.Refused("handoff acknowledge: the writer cannot acknowledge its own handoff")
        receipts = [row["session"] for row in rows if row["verb"] == "acknowledge"]
        if session in receipts:
            return []
        now = lib.now_stamp()
        _append(record, now, session, "acknowledge")
        if state == "pending":
            record["fm"]["state"] = "acknowledged"
        engine.save(record)
        return []

    if verb == "retire":
        if state == "retired":
            raise lib.Refused("handoff retire: the handoff is already retired")
        if state not in ("pending", "acknowledged"):
            raise lib.Refused("handoff retire: the handoff is not current")
        now = lib.now_stamp()
        _append(record, now, session, "retire", reason)
        record["fm"]["state"] = "retired"
        record["fm"]["resolved_at"] = now
        engine.save(record)
        return []


def _entries() -> Path:
    return Path(__file__).resolve().parents[4] / ".agents" / "state" / "entries"


def _age_from_id(value: str | None) -> str:
    return lib.view_id_stamp(value)


def _age_from_resolved(value: str | None) -> str:
    return lib.view_stamp(value)


def _title(record: dict) -> str:
    title = record["h1"] or ""
    if title.startswith(TITLE_PREFIX):
        title = title[len(TITLE_PREFIX) :].strip()
    return title or record["fm"]["id"]


def view(engine, records: list[dict], name: str, now: str) -> list[dict]:
    lines: list[dict] = []
    if name == "current":
        for record in records:
            fields = record["fm"]
            state = fields.get("state")
            if state not in ("pending", "acknowledged"):
                continue
            lines.append(
                {
                    "section": "Handoffs",
                    "order": (0 if state == "pending" else 1, fields["id"]),
                    "status": state,
                    "id": fields["id"],
                    "title": _title(record),
                    "time": _age_from_id(fields.get("id")),
                }
            )
        return lines

    for record in records:
        fields = record["fm"]
        if fields.get("state") != "retired":
            continue
        lines.append(
            {
                "section": "Handoffs",
                "order": (lib.stamp_sort_key(fields.get("resolved_at")), fields["id"]),
                "status": "retired",
                "id": fields["id"],
                "title": _title(record),
                "time": _age_from_resolved(fields.get("resolved_at")),
            }
        )
    return lines


def count(engine, records: list[dict], name: str) -> int:
    if name == "current":
        return sum(1 for record in records if record["fm"].get("state") in ("pending", "acknowledged"))
    return sum(1 for record in records if record["fm"].get("state") == "retired")



def replay(engine, record: dict, events: list[dict]) -> list[str]:
    """Rebuild the handoff state from its receipts and retirement events."""
    where = record["path"].name
    problems: list[str] = []
    fields = record["fm"]
    written_by = fields.get("written_by")
    state = "pending"
    receipts: list[str] = []
    retirements: list[dict] = []
    resolved_at: str | None = None
    for row in events:
        verb = row["verb"]
        session = row["session"]
        text = (row.get("text") or "").strip()
        if verb == "acknowledge":
            if state == "retired":
                problems.append(f"{where}: BEHAVE-1 a receipt cannot follow retirement")
                continue
            if session == written_by:
                problems.append(f"{where}: BEHAVE-2 the writer cannot acknowledge its own handoff")
                continue
            if session in receipts:
                problems.append(f"{where}: BEHAVE-2 duplicate receipt from {session}")
                continue
            receipts.append(session)
            state = "acknowledged"
        elif verb == "retire":
            if state == "retired":
                problems.append(f"{where}: BEHAVE-1 a handoff can be retired only once")
                continue
            if not text:
                problems.append(f"{where}: BEHAVE-2 a retirement event needs a reason")
            retirements.append(row)
            state = "retired"
            resolved_at = row["at"]

    front_state = fields.get("state")
    front_resolved = fields.get("resolved_at")
    if front_state == "pending" and (receipts or retirements):
        problems.append(f"{where}: BEHAVE-3 a pending handoff has no receipts or retirement")
    elif front_state == "acknowledged":
        if not receipts:
            problems.append(f"{where}: BEHAVE-3 an acknowledged handoff needs at least one receipt")
        if retirements:
            problems.append(f"{where}: BEHAVE-3 an acknowledged handoff is still current")
    elif front_state == "retired":
        if len(retirements) != 1:
            problems.append(f"{where}: BEHAVE-3 a retired handoff needs one retirement event")
        if not events or events[-1]["verb"] != "retire":
            problems.append(f"{where}: BEHAVE-3 a retired handoff needs retirement as its last event")
        if len(retirements) == 1 and resolved_at and front_resolved:
            try:
                matches = lib.parse_stamp(resolved_at) == lib.parse_stamp(front_resolved)
            except lib.UsageError:
                matches = True
            if not matches:
                problems.append(f"{where}: BEHAVE-3 resolved_at does not match the retirement event time")

    if front_state != state:
        problems.append(f"{where}: BEHAVE-3 state does not match the Events replay")
    expected_resolved = resolved_at if state == "retired" else None
    if front_resolved != expected_resolved:
        problems.append(f"{where}: BEHAVE-3 resolved_at does not match the Events replay")
    return problems


def problems(engine, record: dict) -> list[str]:
    where = record["path"].name
    problems: list[str] = []
    found = record["sections"]
    expected = SECTIONS + [EVENTS]
    if list(found) != expected:
        problems.append(f"{where}: SHAPE-4 sections must be {expected}, found {list(found)}")
    if not (record["h1"] or "").startswith(TITLE_PREFIX):
        problems.append(f"{where}: SHAPE-3 the H1 must start with '{TITLE_PREFIX}'")
    for section in SECTIONS:
        text = found.get(section, "")
        if not text.strip():
            problems.append(f"{where}: SHAPE-4 section {section!r} must not be empty")
        if "<!-- fill:" in text:
            problems.append(f"{where}: SHAPE-4 section {section!r} still has a fill placeholder")

    fields = record["fm"]
    for key in ("task", "tasks", "claimed_by", "dismissed_reason"):
        if key in fields:
            problems.append(
                f"{where}: BEHAVE-3 field {key!r} is not a handoff field; handoffs have no task relation"
            )
    for key in fields:
        if key.startswith("legacy_"):
            problems.append(f"{where}: BEHAVE-3 field {key!r} is not a handoff field; legacy fields are not supported")
    return problems
