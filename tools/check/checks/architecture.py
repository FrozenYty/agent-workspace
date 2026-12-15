"""Tool order and its documented, config and owner-document surfaces."""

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


def _documented(path: Path) -> tuple[list[str], dict[str, str]]:
    if not path.exists():
        return [], {}
    lines = path.read_text(encoding="utf-8").splitlines()
    names: list[str] = []
    required: dict[str, str] = {}
    in_tools = False
    header: list[str] | None = None
    required_index: int | None = None
    for line in lines:
        if line.startswith("## "):
            in_tools = line[3:].strip() == "Tools"
            header = None
            required_index = None
            continue
        if not in_tools or not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 2:
            continue
        if all(set(cell) <= {"-", ":", " "} for cell in cells):
            continue
        if header is None:
            if cells[0].strip("`").strip().lower() == "tool":
                header = cells
                required_index = next(
                    (
                        index
                        for index, cell in enumerate(header)
                        if cell.strip().lower().startswith("required")
                    ),
                    None,
                )
                continue
        name = cells[0].strip("`").strip()
        if not name:
            continue
        names.append(name)
        if required_index is not None:
            required[name] = cells[required_index] if required_index < len(cells) else ""
    return names, required


def _required_flag(value: str) -> bool | None:
    text = value.strip().lower()
    if text.startswith("optional"):
        return True
    if text.startswith("required"):
        return False
    return None


def _manifests() -> tuple[dict[str, tuple[int | None, bool]], list[str]]:
    found: dict[str, tuple[int | None, bool]] = {}
    base_orders: dict[int, str] = {}
    problems: list[str] = []
    for path in sorted(TOOLS.glob("*/tool.toml")):
        relative = path.relative_to(lib.ROOT).as_posix()
        try:
            with path.open("rb") as handle:
                data = tomllib.load(handle)
        except (OSError, tomllib.TOMLDecodeError) as exc:
            problems.append(f"{relative}: ARCH-1 unreadable manifest: {exc}")
            continue
        name = str(data.get("name") or path.parent.name)
        if name in found:
            problems.append(f"{relative}: ARCH-1 duplicate tool name {name!r}")
            continue
        optional = bool(data.get("optional", False))
        base_order = data.get("base_order")
        if base_order is not None:
            if isinstance(base_order, bool) or not isinstance(base_order, int) or base_order <= 0:
                problems.append(f"{relative}: ARCH-1 base_order must be a positive integer")
                base_order = None
            elif optional:
                problems.append(f"{relative}: ARCH-1 base_order is only for required tools")
                base_order = None
            elif base_order in base_orders:
                problems.append(
                    f"{relative}: ARCH-1 base_order {base_order} is already used by {base_orders[base_order]}"
                )
                base_order = None
            else:
                base_orders[base_order] = name
        found[name] = (base_order, optional)
    return found, problems


def _tool_table_problems(found: dict[str, tuple[int | None, bool]], expected: list[str]) -> list[str]:
    issues: list[str] = []
    for relative, path in DOCUMENTS:
        documented, required = _documented(path)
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
        for name, value in required.items():
            if name not in found:
                continue
            flag = _required_flag(value)
            optional = found[name][1]
            if flag is None:
                issues.append(
                    f"{relative}: ARCH-1 Required? for {name!r} must say required or optional"
                )
            elif flag != optional:
                want = "optional" if optional else "required"
                issues.append(
                    f"{relative}: ARCH-1 Required? for {name!r} is {value!r}, expected {want}"
                )
    return issues


def _owner_document_problems() -> list[str]:
    issues: list[str] = []
    for path in sorted(TOOLS.glob("*/tool.toml")):
        if not (path.parent / "README.md").is_file():
            name = path.parent.name
            issues.append(f"tools/{name}/README.md: ARCH-2 owner document is missing")
    return issues


def _config_problems(expected: list[str]) -> list[str]:
    issues: list[str] = []
    config = lib.load_config()
    known = set(expected)
    tools = config.get("tools", {})
    if isinstance(tools, dict):
        unknown = [name for name in tools if name not in known]
        if unknown:
            issues.append(f"config.toml: ARCH-3 [tools] names unknown tools {unknown!r}")
        wanted = [name for name in expected if name in tools]
        actual = list(tools)
        if actual != wanted:
            issues.append(
                f"config.toml: ARCH-3 [tools] order is {actual!r}, expected {wanted!r}"
            )
    prefixes = config.get("ids", {}).get("prefixes", {})
    if isinstance(prefixes, dict):
        unknown = [name for name in prefixes if name not in known]
        if unknown:
            issues.append(f"config.toml: ARCH-3 [ids.prefixes] names unknown tools {unknown!r}")
        wanted = [name for name in expected if name in prefixes]
        actual = list(prefixes)
        if actual != wanted:
            issues.append(
                f"config.toml: ARCH-3 [ids.prefixes] order is {actual!r}, expected {wanted!r}"
            )
    return issues


def problems() -> list[str]:
    found, issues = _manifests()
    expected = lib.canonical_tool_order(found)
    issues.extend(_tool_table_problems(found, expected))
    issues.extend(_owner_document_problems())
    issues.extend(_config_problems(expected))
    return issues
