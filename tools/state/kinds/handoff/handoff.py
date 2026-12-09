"""Handoff kind: a message from one session to the next about one task."""

from __future__ import annotations

from pathlib import Path

import lib

KIND = "handoff"
PREFIX = "HND"
SECTIONS = ["Why now", "Where it stands", "Next", "Will bite", "Evidence"]
PLACEHOLDER = {
    "Why now": "why this session stops",
    "Where it stands": "one paragraph; point at the task instead of repeating it",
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
    return "\n".join(lines) + "\n"


def _flag(argv: list[str], name: str) -> str:
    for index, value in enumerate(argv):
        if value == f"--{name}":
            if index + 1 >= len(argv):
                raise lib.UsageError(f"handoff: --{name} needs a value")
            return argv[index + 1]
    raise lib.UsageError(f"handoff: --{name} is required")


def _first(argv: list[str]) -> str:
    for value in argv:
        if not value.startswith("--"):
            return value
    raise lib.UsageError("handoff: an ID is required")


def handle(engine, verb: str, argv: list[str]) -> list[dict]:
    session = engine.require_session()

    if verb == "new":
        task_value = _first(argv)
        title = _flag(argv, "title").strip()
        if not title:
            raise lib.UsageError("handoff new: --title must not be empty")
        task = engine.find("task", task_value)
        if task["fm"].get("progress") != "open":
            raise lib.Refused("handoff new: the task is terminal")
        if task["fm"].get("claimed_by") != session:
            raise lib.Refused("handoff new: the current session does not hold the task")
        value = lib.new_id(PREFIX, int(engine.config["ids"]["prefix_length"]), _entries())
        fields = {
            "kind": KIND,
            "id": value,
            "task": task_value,
            "state": "pending",
            "written_by": session,
            "claimed_by": None,
        }
        record = {"path": _entries() / f"{value}.md", "fm": fields, "body": _scaffold(title)}
        engine.save(record)
        print(value)
        return []

    value = _first(argv)
    record = engine.find(KIND, value)
    state = record["fm"].get("state")

    if verb == "claim":
        if state != "pending":
            raise lib.Refused("handoff claim: the handoff is not pending")
        record["fm"]["state"] = "claimed"
        record["fm"]["claimed_by"] = session
        engine.save(record)
        return [
            {
                "name": "handoff.claimed",
                "payload": {"handoff": value, "task": record["fm"]["task"], "session": session},
            }
        ]

    if verb == "dismiss":
        if state != "pending":
            raise lib.Refused("handoff dismiss: the handoff is not pending")
        reason = _flag(argv, "reason")
        record["fm"]["state"] = "dismissed"
        record["fm"]["claimed_by"] = None
        record["fm"]["dismissed_reason"] = reason
        engine.save(record)
        return [
            {
                "name": "handoff.dismissed",
                "payload": {"handoff": value, "task": record["fm"]["task"], "reason": reason},
            }
        ]

    raise lib.UsageError(f"handoff: unknown command {verb!r}")


def apply(engine, event: dict) -> None:
    name = event.get("name")
    payload = event.get("payload", {})
    if name not in ("task.claimed", "task.void"):
        return
    for record in engine.records_of(KIND):
        if record["fm"].get("task") != payload.get("task"):
            continue
        if record["fm"].get("state") != "pending":
            continue
        if name == "task.claimed":
            record["fm"]["state"] = "claimed"
            record["fm"]["claimed_by"] = payload.get("session")
        else:
            record["fm"]["state"] = "dismissed"
            record["fm"]["claimed_by"] = None
            record["fm"]["dismissed_reason"] = f"task void: {payload.get('reason', '')}".strip()
        engine.save(record)


def _entries() -> Path:
    return Path(__file__).resolve().parents[4] / ".agents" / "state" / "entries"


def _age_from_id(value: str) -> str:
    import re
    from datetime import datetime, timezone

    match = re.search(r"(\d{8})T(\d{6})Z", value)
    if not match:
        return "?"
    when = datetime.strptime(match.group(1) + match.group(2), "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
    seconds = (datetime.now(timezone.utc) - when).total_seconds()
    if seconds < 60:
        return "just now"
    if seconds < 3600:
        return f"{int(seconds // 60)}m"
    if seconds < 86400:
        return f"{int(seconds // 3600)}h"
    return f"{int(seconds // 86400)}d"


def view(engine, records: list[dict], name: str, now: str) -> list[dict]:
    lines: list[dict] = []
    if name == "current":
        latest: dict[str, dict] = {}
        for record in records:
            if record["fm"].get("state") != "pending":
                continue
            task = record["fm"].get("task")
            current = latest.get(task)
            if current is None or record["fm"]["id"] > current["fm"]["id"]:
                latest[task] = record
        for task_value in sorted(latest):
            record = latest[task_value]
            try:
                subject = engine.find("task", task_value)["h1"] or task_value
            except lib.UsageError:
                subject = task_value
            lines.append(
                {
                    "section": "Handoffs",
                    "order": (0, task_value),
                    "text": f"- [pending] {record['fm']['id']} — {subject} · written_by {record['fm']['written_by']} · {_age_from_id(record['fm']['id'])}",
                }
            )
        return lines
    for record in records:
        if record["fm"].get("state") not in ("claimed", "dismissed"):
            continue
        task_value = record["fm"].get("task")
        try:
            subject = engine.find("task", task_value)["h1"] or task_value
        except lib.UsageError:
            subject = task_value
        lines.append(
            {
                "section": "Handoffs",
                "order": (0, record["fm"]["id"]),
                "text": f"- [{record['fm']['state']}] {record['fm']['id']} — {subject} · {_age_from_id(record['fm']['id'])}",
            }
        )
    return lines


def counts(engine, records: list[dict], name: str) -> list[tuple[str, int]]:
    if name == "current":
        tasks = {r["fm"].get("task") for r in records if r["fm"].get("state") == "pending"}
        return [("pending handoffs", len(tasks))]
    claimed = sum(1 for r in records if r["fm"].get("state") == "claimed")
    dismissed = sum(1 for r in records if r["fm"].get("state") == "dismissed")
    return [("claimed handoffs", claimed), ("dismissed handoffs", dismissed)]


def problems(engine, record: dict) -> list[str]:
    where = record["path"].name
    problems: list[str] = []
    found = record["sections"]
    order = list(found)
    if order != SECTIONS:
        problems.append(f"{where}: SHAPE-4 sections must be {SECTIONS}, found {order}")
    if not (record["h1"] or "").startswith("Handoff — "):
        problems.append(f"{where}: SHAPE-3 the H1 must start with 'Handoff — '")
    for section in SECTIONS:
        if "<!-- fill:" in found.get(section, ""):
            problems.append(f"{where}: SHAPE-4 section {section!r} still has a fill placeholder")
    fields = record["fm"]
    state = fields.get("state")
    if state not in ("pending", "claimed", "dismissed"):
        problems.append(f"{where}: SHAPE-2 state is not a known value")
    if state == "claimed" and not fields.get("claimed_by"):
        problems.append(f"{where}: SHAPE-2 claimed handoff has no claimed_by")
    if state != "claimed" and fields.get("claimed_by"):
        problems.append(f"{where}: SHAPE-2 non-claimed handoff has claimed_by")
    ledger = engine.ledger()
    for key in ("written_by", "claimed_by"):
        value = fields.get(key)
        if value and value not in ledger:
            problems.append(f"{where}: REF-1 unknown session {value}")
    task_value = fields.get("task")
    try:
        task = engine.find("task", task_value)
    except lib.UsageError:
        problems.append(f"{where}: REF-2 task {task_value!r} does not exist")
    else:
        if state == "pending" and task["fm"].get("progress") != "open":
            problems.append(f"{where}: REF-2 a pending handoff must point at an open task")
    return problems
