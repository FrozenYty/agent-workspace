"""Cross-area contract from offers in tenure logs to state handoff records."""

from __future__ import annotations

import sys
sys.dont_write_bytecode = True
import re

import lib

EVENT_RE = re.compile(
    r"^- (?P<at>\S+) \[(?P<session>[^\]]+)\] (?P<verb>[a-z]+)(?:: (?P<text>.*))?$"
)


def problems(ctx) -> list[str]:
    if "identity" not in ctx.tools or "state" not in ctx.tools:
        return []
    tenures = ctx.root / ".agents" / "identity" / "tenures"
    entries = ctx.root / ".agents" / "state" / "entries"
    if not tenures.exists():
        return []
    found: list[str] = []
    for path in sorted(tenures.glob("*.md")):
        try:
            fields, body = lib.parse_markdown(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, lib.WorkspaceError):
            continue
        if fields.get("role") is None:
            continue
        events = lib.sections(body).get("Events", "")
        for raw in events.splitlines():
            match = EVENT_RE.match(raw.strip())
            if not match or match.group("verb") != "offer":
                continue
            handoff = match.group("text")
            if not handoff:
                continue
            actor = match.group("session")
            target = entries / f"{handoff}.md"
            if not target.is_file():
                found.append(f"{path.name}: REF-2 offer handoff {handoff} does not exist")
                continue
            try:
                hand_fields, _hand_body = lib.parse_markdown(target.read_text(encoding="utf-8"))
            except (OSError, UnicodeError, lib.WorkspaceError):
                found.append(f"{path.name}: REF-2 offer handoff {handoff} is unreadable")
                continue
            if hand_fields.get("protocol") != "handoff":
                found.append(f"{path.name}: REF-2 offer handoff {handoff} is not a handoff record")
            elif hand_fields.get("written_by") != actor:
                found.append(
                    f"{path.name}: REF-2 offer handoff {handoff} was not written by {actor}"
                )
    return found
