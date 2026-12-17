"""Task protocol: progress, claim and waiting."""

from __future__ import annotations

import sys
sys.dont_write_bytecode = True
from pathlib import Path

import eventlog
import lib

PROTOCOL = "task"
PREFIX = "TSK"
SECTIONS = ["Goal", "Context", "Done when", "Plan", "Notes"]
EVENTS = "Events"
EVENT_VERBS = ("new", "claim", "yield", "adopt", "wait", "wake", "finish", "cancel", "reopen", "note")
FILL = "<!-- fill:"
PLACEHOLDER = {
    "Goal": "destination",
    "Context": "why now, constraints, links",
    "Done when": "checkable conditions",
    "Plan": "ordered steps",
    "Notes": "attempts, findings, open questions",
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
    lines = [f"# {title}", ""]
    for section in SECTIONS:
        lines.append(f"## {section}")
        lines.append(f"<!-- fill: {PLACEHOLDER[section]} -->")
        lines.append("")
    lines.append(f"## {EVENTS}")
    lines.append(eventlog.MARKER)
    return "\n".join(lines) + "\n"


def _flag(argv: list[str], name: str) -> str:
    for index, value in enumerate(argv):
        if value == f"--{name}":
            if index + 1 >= len(argv):
                raise lib.UsageError(f"task: --{name} needs a value")
            return argv[index + 1]
    raise lib.UsageError(f"task: --{name} is required")


def _first(argv: list[str]) -> str:
    for value in argv:
        if not value.startswith("--"):
            return value
    raise lib.UsageError("task: a task ID is required")


def _record(engine, value: str) -> dict:
    return engine.find(PROTOCOL, value)


def _holder(engine, record: dict) -> str:
    session = engine.session
    if record["fm"].get("claimed_by") != session:
        raise lib.Refused("task: the current session does not hold this task")
    return session


def _open(record: dict) -> None:
    if record["fm"].get("progress") != "open":
        raise lib.Refused("task: the task is terminal")


def _append(engine, record: dict, verb: str, text: str | None = None, at: str | None = None) -> None:
    session = engine.require_session()
    eventlog.append(record, at=at or lib.now_stamp(), session=session, verb=verb, text=text, section=EVENTS)
    engine.save(record)


def _events(record: dict) -> list[dict]:
    return eventlog.rows(record, EVENTS)


def _last(events: list[dict], verbs: tuple[str, ...]) -> dict | None:
    for event in reversed(events):
        if event["verb"] in verbs:
            return event
    return None


def _age_from_id(value: str) -> str:
    return lib.view_id_stamp(value)


def _age_from_event(event: dict | None) -> str:
    if not event:
        return "?"
    return lib.view_stamp(event.get("at"))


def _age_from_resolved(value: str | None) -> str:
    return lib.view_stamp(value)


def handle(engine, verb: str, argv: list[str]) -> list[dict]:
    if verb == "new":
        title = _flag(argv, "title").strip()
        if not title:
            raise lib.UsageError("task new: --title must not be empty")
        session = engine.require_session()
        config = engine.config
        value = lib.new_id(PREFIX, int(config["ids"]["prefix_length"]), engine_entries())
        fields = {"protocol": PROTOCOL, "id": value, "progress": "open", "claimed_by": None, "waiting_for": None, "resolved_at": None}
        record = {"path": engine_entries() / f"{value}.md", "fm": fields, "body": _scaffold(title)}
        engine.save(record)
        _append(engine, record, "new")
        print(value)
        return []

    value = _first(argv)
    record = _record(engine, value)
    progress = record["fm"].get("progress")

    if verb == "claim":
        _open(record)
        if record["fm"].get("claimed_by"):
            raise lib.Refused("task claim: the task is already claimed")
        session = engine.require_session()
        record["fm"]["claimed_by"] = session
        _append(engine, record, "claim")
        return []

    if verb == "yield":
        session = _holder(engine, record)
        record["fm"]["claimed_by"] = None
        _append(engine, record, "yield")
        return []

    if verb == "adopt":
        _open(record)
        holder = record["fm"].get("claimed_by")
        if not holder:
            raise lib.Refused("task adopt: the task is not claimed")
        session = engine.require_session()
        if holder == session:
            raise lib.Refused("task adopt: the current session already holds this task")
        reason = " ".join(_flag(argv, "reason").split())
        if not reason:
            raise lib.UsageError("task adopt: --reason must not be empty")
        record["fm"]["claimed_by"] = session
        _append(engine, record, "adopt", reason)
        return []

    if verb == "wait":
        _open(record)
        _holder(engine, record)
        text = " ".join(item for item in argv[1:] if not item.startswith("--")).strip()
        if not text:
            raise lib.UsageError("task wait: a waiting text is required")
        record["fm"]["waiting_for"] = text
        _append(engine, record, "wait", text)
        return []

    if verb == "wake":
        _open(record)
        _holder(engine, record)
        if not record["fm"].get("waiting_for"):
            raise lib.Refused("task wake: the task is not waiting")
        record["fm"]["waiting_for"] = None
        _append(engine, record, "wake")
        return []

    if verb == "finish":
        _open(record)
        _holder(engine, record)
        checked = _flag(argv, "checked").strip()
        if not checked:
            raise lib.UsageError("task finish: --checked must not be empty")
        if "->" not in checked and "→" not in checked:
            raise lib.UsageError("task finish: --checked must record 'what ran -> what came back'")
        now = lib.now_stamp()
        record["fm"].update({"progress": "done", "claimed_by": None, "waiting_for": None, "resolved_at": now})
        _append(engine, record, "finish", checked, at=now)
        return []

    if verb == "cancel":
        _open(record)
        _holder(engine, record)
        reason = " ".join(_flag(argv, "reason").split())
        if not reason:
            raise lib.UsageError("task cancel: --reason must not be empty")
        now = lib.now_stamp()
        record["fm"].update({"progress": "void", "claimed_by": None, "waiting_for": None, "resolved_at": now})
        _append(engine, record, "cancel", reason, at=now)
        return []

    if verb == "reopen":
        if progress not in ("done", "void"):
            raise lib.Refused("task reopen: the task is already open")
        reason = " ".join(_flag(argv, "reason").split())
        if not reason:
            raise lib.UsageError("task reopen: --reason must not be empty")
        record["fm"].update({"progress": "open", "claimed_by": None, "waiting_for": None, "resolved_at": None})
        _append(engine, record, "reopen", reason)
        return []

    if verb == "note":
        text = " ".join(item for item in argv[1:] if not item.startswith("--")).strip()
        if not text:
            raise lib.UsageError("task note: a note is required")
        _append(engine, record, "note", text)
        return []

    raise lib.UsageError(f"task: unknown command {verb!r}")


def engine_entries() -> Path:
    return Path(__file__).resolve().parents[4] / ".agents" / "state" / "entries"


def view(engine, records: list[dict], name: str, now: str) -> list[dict]:
    lines: list[dict] = []
    for record in records:
        fields = record["fm"]
        events = _events(record)
        value = fields["id"]
        subject = record["h1"] or value
        if name == "current":
            if fields.get("progress") != "open":
                continue
            if fields.get("waiting_for"):
                last = _last(events, ("wait",))
                order = (1, value)
                status = "waiting"
                when = _age_from_event(last)
            elif fields.get("claimed_by"):
                last = _last(events, ("claim", "adopt"))
                order = (2, value)
                status = "claimed"
                when = _age_from_event(last)
            else:
                order = (0, value)
                status = "open"
                when = _age_from_id(value)
            lines.append(
                {"section": "Tasks", "order": order, "status": status, "id": value, "title": subject, "time": when}
            )
        else:
            if fields.get("progress") not in ("done", "void"):
                continue
            lines.append(
                {
                    "section": "Tasks",
                    "order": (lib.stamp_sort_key(fields.get("resolved_at")), value),
                    "status": fields["progress"],
                    "id": value,
                    "title": subject,
                    "time": _age_from_resolved(fields.get("resolved_at")),
                }
            )
    return lines


def count(engine, records: list[dict], name: str) -> int:
    if name == "current":
        return sum(1 for record in records if record["fm"].get("progress") == "open")
    return sum(1 for record in records if record["fm"].get("progress") in ("done", "void"))


def replay(engine, record: dict, events: list[dict]) -> list[str]:
    """Rebuild progress, claim, waiting and resolution from the task Events."""
    where = record["path"].name
    problems: list[str] = []
    state = {"progress": "open", "claimed_by": None, "waiting_for": None, "resolved_at": None}
    seen_new = False
    for index, row in enumerate(events):
        verb = row["verb"]
        actor = row["session"]
        at = row["at"]
        text = (row.get("text") or "").strip()
        if verb == "new":
            if index != 0 or seen_new:
                problems.append(f"{where}: BEHAVE-1 new must be the first event")
            seen_new = True
            if text:
                problems.append(f"{where}: BEHAVE-1 new takes no text")
            continue
        if not seen_new:
            problems.append(f"{where}: BEHAVE-1 a task needs a leading new event")
            seen_new = True
        if verb in ("claim", "yield", "wake") and text:
            problems.append(f"{where}: BEHAVE-1 {verb} takes no text")
        if verb == "claim":
            if state["progress"] != "open":
                problems.append(f"{where}: BEHAVE-1 claim requires an open task")
            elif state["claimed_by"] is not None:
                problems.append(f"{where}: BEHAVE-1 claim requires an unclaimed task")
            else:
                state["claimed_by"] = actor
        elif verb == "yield":
            if state["progress"] != "open" or state["claimed_by"] != actor:
                problems.append(f"{where}: BEHAVE-1 yield requires the holder")
            else:
                state["claimed_by"] = None
        elif verb == "adopt":
            if state["progress"] != "open":
                problems.append(f"{where}: BEHAVE-1 adopt requires an open task")
            elif state["claimed_by"] is None:
                problems.append(f"{where}: BEHAVE-1 adopt requires a claimed task")
            elif state["claimed_by"] == actor:
                problems.append(f"{where}: BEHAVE-1 adopt requires another holder")
            elif not text:
                problems.append(f"{where}: BEHAVE-2 adopt needs a reason")
            else:
                state["claimed_by"] = actor
        elif verb == "wait":
            if state["progress"] != "open" or state["claimed_by"] != actor:
                problems.append(f"{where}: BEHAVE-1 wait requires the holder")
            elif not text:
                problems.append(f"{where}: BEHAVE-2 wait needs waiting text")
            else:
                state["waiting_for"] = text
        elif verb == "wake":
            if state["progress"] != "open" or state["claimed_by"] != actor:
                problems.append(f"{where}: BEHAVE-1 wake requires the holder")
            elif state["waiting_for"] is None:
                problems.append(f"{where}: BEHAVE-1 wake requires a waiting task")
            else:
                state["waiting_for"] = None
        elif verb == "finish":
            if state["progress"] != "open" or state["claimed_by"] != actor:
                problems.append(f"{where}: BEHAVE-1 finish requires the holder")
            elif "->" not in text and "→" not in text:
                problems.append(f"{where}: BEHAVE-3 finish does not record a check result")
            else:
                state.update({"progress": "done", "claimed_by": None, "waiting_for": None, "resolved_at": at})
        elif verb == "cancel":
            if state["progress"] != "open" or state["claimed_by"] != actor:
                problems.append(f"{where}: BEHAVE-1 cancel requires the holder")
            elif not text:
                problems.append(f"{where}: BEHAVE-2 cancel needs a reason")
            else:
                state.update({"progress": "void", "claimed_by": None, "waiting_for": None, "resolved_at": at})
        elif verb == "reopen":
            if state["progress"] not in ("done", "void"):
                problems.append(f"{where}: BEHAVE-1 reopen requires a terminal task")
            elif not text:
                problems.append(f"{where}: BEHAVE-2 reopen needs a reason")
            else:
                state.update({"progress": "open", "claimed_by": None, "waiting_for": None, "resolved_at": None})
        elif verb == "note":
            if not text:
                problems.append(f"{where}: BEHAVE-2 note needs text")
        # unknown verbs are reported by the shared eventlog envelope check.

    for field in ("progress", "claimed_by", "waiting_for", "resolved_at"):
        if record["fm"].get(field) != state[field]:
            problems.append(f"{where}: BEHAVE-3 {field} does not match the Events replay")
    return problems


def problems(engine, record: dict) -> list[str]:
    where = record["path"].name
    problems: list[str] = []
    found = record["sections"]
    expected = SECTIONS + [EVENTS]
    if list(found) != expected:
        problems.append(f"{where}: SHAPE-4 sections must be {expected}, found {list(found)}")
    if not record["h1"]:
        problems.append(f"{where}: SHAPE-3 the task subject H1 is missing")
    for section in SECTIONS:
        text = found.get(section, "")
        if not text.strip():
            problems.append(f"{where}: SHAPE-4 section {section!r} must not be empty")
        if FILL in text:
            problems.append(f"{where}: SHAPE-4 section {section!r} still has a fill placeholder")
    return problems
