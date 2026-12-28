"""Cross-area contract from role offers to their state handoff records."""

from __future__ import annotations

import sys
sys.dont_write_bytecode = True

import lib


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
            fields, _body = lib.parse_markdown(path.read_text(encoding="utf-8"))
        except (OSError, lib.WorkspaceError):
            continue
        if fields.get("event") != "offer":
            continue
        handoff = fields.get("handoff")
        if not isinstance(handoff, str) or not handoff:
            continue
        target = entries / f"{handoff}.md"
        if not target.is_file():
            found.append(f"{path.name}: REF-2 offer handoff {handoff} does not exist")
            continue
        try:
            hand_fields, _hand_body = lib.parse_markdown(target.read_text(encoding="utf-8"))
        except (OSError, lib.WorkspaceError):
            found.append(f"{path.name}: REF-2 offer handoff {handoff} is unreadable")
            continue
        if hand_fields.get("protocol") != "handoff":
            found.append(f"{path.name}: REF-2 offer handoff {handoff} is not a handoff record")
        elif hand_fields.get("written_by") != fields.get("written_by"):
            found.append(
                f"{path.name}: REF-2 offer handoff {handoff} was not written by "
                f"{fields.get('written_by')}"
            )
    return found
