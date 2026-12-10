"""Succession protocol: a state-owned message from one identity holder to the next."""

from __future__ import annotations

import re
import sys
sys.dont_write_bytecode = True
from datetime import datetime, timezone
from pathlib import Path

import lib

PROTOCOL = "succession"
PREFIX = "SUC"
SECTIONS = ["Why now", "Where the identity stands", "Next", "Will bite", "Evidence"]
FILL = "<!-- fill:"
IDENTITY_RE = re.compile(r"^[A-Z]{3}\d{8}T\d{6}Z[0-9A-Z]{4}$")
PLACEHOLDER = {
    "Why now": "why this holder stops",
    "Where the identity stands": "the identity's overall state, not a task summary",
    "Next": "the first concrete act of the successor",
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
    lines = [f"# Succession — {title}", ""]
    for section in SECTIONS:
        lines.append(f"## {section}")
        lines.append(f"<!-- fill: {PLACEHOLDER[section]} -->")
        lines.append("")
    return "\n".join(lines) + "\n"


def _flag(argv: list[str], name: str) -> str:
    for index, value in enumerate(argv):
        if value == f"--{name}":
            if index + 1 >= len(argv):
                raise lib.UsageError(f"succession: --{name} needs a value")
            return argv[index + 1]
    raise lib.UsageError(f"succession: --{name} is required")


def _first(argv: list[str]) -> str:
    for value in argv:
        if not value.startswith("--"):
            return value
    raise lib.UsageError("succession: an ID is required")


def _entries() -> Path:
    return Path(__file__).resolve().parents[4] / ".agents" / "state" / "entries"


def _age_from_id(value: str) -> str:
    match = re.search(r"(\d{8})T(\d{6})Z", value)
    if not match:
        return "?"
    when = datetime.strptime(match.group(1) + match.group(2), "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
    seconds = (lib.host().clock.now_utc() - when).total_seconds()
    if seconds < 60:
        return "just now"
    if seconds < 3600:
        return f"{int(seconds // 60)}m"
    if seconds < 86400:
        return f"{int(seconds // 3600)}h"
    return f"{int(seconds // 86400)}d"


def _age_from_resolved(value: str | None) -> str:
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


def handle(engine, verb: str, argv: list[str]) -> list[dict]:
    session = engine.require_session()

    if verb == "new":
        identity = _first(argv)
        title = _flag(argv, "title").strip()
        if not IDENTITY_RE.match(identity):
            raise lib.UsageError("succession new: identity must be a three-letter identity address")
        if not title:
            raise lib.UsageError("succession new: --title must not be empty")
        for record in engine.records_of(PROTOCOL):
            if record["fm"].get("identity") == identity and record["fm"].get("state") == "offered":
                raise lib.Refused("succession new: this identity already has an offered succession")
        value = lib.new_id(PREFIX, int(engine.config["ids"]["prefix_length"]), _entries())
        fields = {
            "protocol": PROTOCOL,
            "id": value,
            "identity": identity,
            "state": "offered",
            "written_by": session,
            "accepted_by": None,
            "synthesis": None,
            "withdrawn_reason": None,
            "resolved_at": None,
        }
        record = {"path": _entries() / f"{value}.md", "fm": fields, "body": _scaffold(title)}
        engine.save(record)
        print(value)
        return []

    value = _first(argv)
    record = engine.find(PROTOCOL, value)
    state = record["fm"].get("state")

    if verb == "accept":
        if state != "offered":
            raise lib.Refused("succession accept: the succession is not offered")
        if record["fm"].get("written_by") == session:
            raise lib.Refused("succession accept: the writer cannot accept its own offer")
        synthesis = _flag(argv, "synthesis").strip()
        if not synthesis:
            raise lib.UsageError("succession accept: --synthesis must not be empty")
        record["fm"].update(
            {
                "state": "accepted",
                "accepted_by": session,
                "synthesis": synthesis,
                "resolved_at": lib.now_local(),
            }
        )
        engine.save(record)
        return []

    if verb == "withdraw":
        if state != "offered":
            raise lib.Refused("succession withdraw: the succession is not offered")
        if record["fm"].get("written_by") != session:
            raise lib.Refused("succession withdraw: only the writer can withdraw")
        reason = _flag(argv, "reason").strip()
        if not reason:
            raise lib.UsageError("succession withdraw: --reason must not be empty")
        record["fm"].update({"state": "withdrawn", "withdrawn_reason": reason, "resolved_at": lib.now_local()})
        engine.save(record)
        return []

    raise lib.UsageError(f"succession: unknown command {verb!r}")


def view(engine, records: list[dict], name: str, now: str) -> list[dict]:
    lines: list[dict] = []
    for record in records:
        fields = record["fm"]
        value = fields["id"]
        title = record["h1"] or value
        if title.startswith("Succession — "):
            title = title[len("Succession — ") :]
        if name == "current":
            if fields.get("state") != "offered":
                continue
            detail = f"{fields['identity']} · written_by {fields['written_by']} · {_age_from_id(value)}"
            lines.append(
                {
                    "section": "Successions",
                    "order": (0, value),
                    "status": "offered",
                    "id": value,
                    "title": title,
                    "detail": detail,
                }
            )
        else:
            if fields.get("state") not in ("accepted", "withdrawn"):
                continue
            detail = f"{fields['identity']} · {_age_from_resolved(fields.get('resolved_at'))}"
            lines.append(
                {
                    "section": "Successions",
                    "order": (0, value),
                    "status": fields["state"],
                    "id": value,
                    "title": title,
                    "detail": detail,
                }
            )
    return lines


def count(engine, records: list[dict], name: str) -> int:
    if name == "current":
        return sum(1 for record in records if record["fm"].get("state") == "offered")
    return sum(1 for record in records if record["fm"].get("state") in ("accepted", "withdrawn"))


def problems(engine, record: dict) -> list[str]:
    where = record["path"].name
    fields = record["fm"]
    state = fields.get("state")
    problems: list[str] = []
    found = record["sections"]
    if list(found) != SECTIONS:
        problems.append(f"{where}: SHAPE-4 sections must be {SECTIONS}, found {list(found)}")
    if not (record["h1"] or "").startswith("Succession — "):
        problems.append(f"{where}: SHAPE-3 the H1 must start with 'Succession — '")
    for section in SECTIONS:
        if FILL in found.get(section, ""):
            problems.append(f"{where}: SHAPE-4 section {section!r} still has a fill placeholder")
    if state not in ("offered", "accepted", "withdrawn"):
        problems.append(f"{where}: SHAPE-2 state is not a known value")
    identity = fields.get("identity")
    if not identity or not IDENTITY_RE.match(str(identity)):
        problems.append(f"{where}: SHAPE-2 identity must be a three-letter identity address")
    ledger = engine.ledger()
    for key in ("written_by", "accepted_by"):
        value = fields.get(key)
        if value and value not in ledger:
            problems.append(f"{where}: REF-1 unknown session {value}")
    if state == "offered":
        if fields.get("accepted_by") or fields.get("synthesis") or fields.get("withdrawn_reason") or fields.get("resolved_at"):
            problems.append(f"{where}: SHAPE-2 offered succession has terminal fields")
        for other in engine.records_of(PROTOCOL):
            if other["path"] == record["path"]:
                continue
            if other["fm"].get("identity") == identity and other["fm"].get("state") == "offered":
                problems.append(f"{where}: SHAPE-2 identity has more than one offered succession")
    elif state == "accepted":
        if not fields.get("accepted_by") or not fields.get("synthesis"):
            problems.append(f"{where}: SHAPE-2 accepted succession needs accepted_by and synthesis")
        if fields.get("accepted_by") == fields.get("written_by"):
            problems.append(f"{where}: SHAPE-2 accepted_by must differ from written_by")
        if fields.get("withdrawn_reason"):
            problems.append(f"{where}: SHAPE-2 accepted succession has withdrawn_reason")
        if not fields.get("resolved_at"):
            problems.append(f"{where}: SHAPE-2 accepted succession needs resolved_at")
    elif state == "withdrawn":
        if not fields.get("withdrawn_reason"):
            problems.append(f"{where}: SHAPE-2 withdrawn succession needs withdrawn_reason")
        if fields.get("accepted_by") or fields.get("synthesis"):
            problems.append(f"{where}: SHAPE-2 withdrawn succession has acceptance fields")
        if not fields.get("resolved_at"):
            problems.append(f"{where}: SHAPE-2 withdrawn succession needs resolved_at")
    return problems
