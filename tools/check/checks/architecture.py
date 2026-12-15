"""Tool tables: completeness and canonical order across architecture, README and roles."""

from __future__ import annotations

import sys
sys.dont_write_bytecode = True
import tomllib
from pathlib import Path

import lib

ARCHITECTURE = lib.ROOT / "docs" / "reference" / "architecture.md"
README = lib.ROOT / "README.md"
ROLES = lib.ROOT / "docs" / "reference" / "roles.md"
DOCUMENTS = (
    ("docs/reference/architecture.md", ARCHITECTURE),
    ("README.md", README),
    ("docs/reference/roles.md", ROLES),
)
TOOLS = lib.ROOT / "tools"


def _documented(path: Path) -> list[str]:
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    names: list[str] = []
    in_tools = False
    for line in lines:
        if line.startswith("## "):
            in_tools = line[3:].strip() == "Tools"
            continue
        if not in_tools or not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 2:
            continue
        name = cells[0].strip("`").strip()
        if not name or name.lower() == "tool" or all(set(cell) <= {"-", ":", " "} for cell in cells):
            continue
        names.append(name)
    return names


def _manifests() -> tuple[dict[str, bool], list[str]]:
    found: dict[str, bool] = {}
    problems: list[str] = []
    for path in sorted(TOOLS.glob("*/tool.toml")):
        try:
            with path.open("rb") as handle:
                data = tomllib.load(handle)
        except (OSError, tomllib.TOMLDecodeError) as exc:
            problems.append(f"{path.relative_to(lib.ROOT)}: ARCH-1 unreadable manifest: {exc}")
            continue
        name = str(data.get("name") or path.parent.name)
        if name in found:
            problems.append(f"{path.relative_to(lib.ROOT)}: ARCH-1 duplicate tool name {name!r}")
        found[name] = bool(data.get("optional", False))
    return found, problems


def problems() -> list[str]:
    found, issues = _manifests()
    expected = lib.canonical_tool_order(found)

    for relative, path in DOCUMENTS:
        documented = _documented(path)
        if not documented:
            issues.append(f"{relative}: ARCH-1 Tools table is missing")
            continue
        if documented != expected:
            missing = [name for name in expected if name not in documented]
            extra = [name for name in documented if name not in expected]
            issues.append(
                f"{relative}: ARCH-1 tool table order is {documented!r}, expected {expected!r}"
                + (f"; missing {missing!r}" if missing else "")
                + (f"; extra {extra!r}" if extra else "")
            )
        if len(set(documented)) != len(documented):
            issues.append(f"{relative}: ARCH-1 tool table repeats a tool")
    return issues
