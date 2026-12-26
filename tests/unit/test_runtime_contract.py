"""The structural half of the root/context contract.

Behavioral isolation tests live in ``tests/integration/kernel/test_runtime_isolation.py``;
this scan catches the old module-global API returning to tool source.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOOLS = ROOT / "tools"

FORBIDDEN = {
    "root global": r"\blib\.ROOT\b",
    "ambient host": r"\blib\.host\s*\(",
    "ambient config": r"\blib\.load_config\b",
    "ambient session": r"\blib\.session_id\b",
    "ambient timestamp": r"\blib\.now_(?:stamp|utc)\s*\(\s*\)",
    "legacy atomic write": r"\blib\.write_text_atomic\b",
    "host singleton": r"\bcurrent_or_build\b",
    "host current": r"\b_CURRENT\b",
}


def test_tools_have_no_module_global_root_or_host_api() -> None:
    found: list[str] = []
    for path in sorted(TOOLS.rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        for label, pattern in FORBIDDEN.items():
            for match in re.finditer(pattern, text):
                line = text.count("\n", 0, match.start()) + 1
                found.append(f"{path.relative_to(ROOT)}:{line}: {label}: {match.group(0)}")
    assert not found, "tools must receive workspace/root state through Context:\n" + "\n".join(found)
