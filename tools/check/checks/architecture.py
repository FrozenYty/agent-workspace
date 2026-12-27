"""Tool order and its documented, config and owner-document surfaces."""

from __future__ import annotations

import sys
sys.dont_write_bytecode = True
import re
import tomllib
from pathlib import Path

import lib

ENABLEMENT_SECTIONS = ("Effects", "Enable", "Verify", "Disable and roll back")
OPTIONAL_ENABLEMENT_SECTION = "When disabled"
POLICY_LINK = "../../docs/reference/optional-tools.md"


def _documents(root: Path) -> tuple[tuple[str, Path], ...]:
    return (
        ("docs/reference/architecture.md", root / "docs" / "reference" / "architecture.md"),
        ("README.md", root / "README.md"),
        ("docs/reference/roles.md", root / "docs" / "reference" / "roles.md"),
    )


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


def _manifests(root: Path) -> tuple[dict[str, tuple[int | None, bool]], list[str]]:
    found: dict[str, tuple[int | None, bool]] = {}
    base_orders: dict[int, str] = {}
    problems: list[str] = []
    for path in sorted((root / "tools").glob("*/tool.toml")):
        relative = path.relative_to(root).as_posix()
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


def _tool_table_problems(
    found: dict[str, tuple[int | None, bool]], expected: list[str], root: Path
) -> list[str]:
    issues: list[str] = []
    for relative, path in _documents(root):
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


def _owner_document_problems(root: Path) -> list[str]:
    issues: list[str] = []
    for path in sorted((root / "tools").glob("*/tool.toml")):
        if not (path.parent / "README.md").is_file():
            name = path.parent.name
            issues.append(f"tools/{name}/README.md: ARCH-2 owner document is missing")
    return issues


def _headings(lines: list[str]) -> list[tuple[int, int, str]]:
    """Return (line index, level, text) for ATX headings outside fenced code blocks."""
    headings: list[tuple[int, int, str]] = []
    fence: tuple[str, int] | None = None
    for index, line in enumerate(lines):
        fence_match = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if fence is None:
            if fence_match:
                marker = fence_match.group(1)
                info = fence_match.group(2)
                if not (marker[0] == "`" and "`" in info):
                    fence = (marker[0], len(marker))
                    continue
        else:
            if (
                fence_match
                and fence_match.group(1)[0] == fence[0]
                and len(fence_match.group(1)) >= fence[1]
                and fence_match.group(2).strip() == ""
            ):
                fence = None
            continue
        heading = re.match(r"^ {0,3}(#{1,6})(?:[ \t]+(.*?))?[ \t]*#*[ \t]*$", line)
        if heading:
            headings.append((index, len(heading.group(1)), (heading.group(2) or "").strip()))
    return headings


def _enablement_h2s(lines: list[str]) -> list[int]:
    return [index for index, level, text in _headings(lines) if level == 2 and text == "Enablement"]


def _config_flag(content: str, name: str, value: str) -> bool:
    header = re.compile(rf"^\s*\[tools\.{re.escape(name)}\]\s*(?:#.*)?$")
    flag = re.compile(rf"^\s*enabled\s*=\s*{value}\s*(?:#.*)?$")
    in_block = False
    for line in content.splitlines():
        if re.match(r"^\s*\[", line):
            in_block = bool(header.match(line))
            continue
        if in_block and flag.match(line):
            return True
    return False


def _markdown_link_targets(lines: list[str], start: int, end: int) -> list[str]:
    targets: list[str] = []
    fence: tuple[str, int] | None = None
    for line in lines[start + 1 : end]:
        fence_match = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if fence is None:
            if fence_match:
                marker = fence_match.group(1)
                if not (marker[0] == "`" and "`" in fence_match.group(2)):
                    fence = (marker[0], len(marker))
                    continue
        else:
            if (
                fence_match
                and fence_match.group(1)[0] == fence[0]
                and len(fence_match.group(1)) >= fence[1]
                and fence_match.group(2).strip() == ""
            ):
                fence = None
            continue
        clean = re.sub(r"`[^`]*`", "", line)
        targets.extend(re.findall(r"\]\(([^)\s]+)\)", clean))
    return targets


def _enablement_problems(name: str, path: Path) -> list[str]:
    relative = f"tools/{name}/README.md"
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        return [f"{relative}: ARCH-4 unreadable owner README: {exc}"]
    headings = _headings(lines)
    enablements = _enablement_h2s(lines)
    if not enablements:
        return [f"{relative}: ARCH-4 missing `## Enablement` section"]
    if len(enablements) > 1:
        return [f"{relative}: ARCH-4 has {len(enablements)} `## Enablement` sections, expected one"]
    start = enablements[0]
    end = next(
        (index for index, level, _ in headings if index > start and level <= 2),
        len(lines),
    )
    h3 = [(index, text) for index, level, text in headings if start < index < end and level == 3]
    names = [text for _, text in h3]
    expected = list(ENABLEMENT_SECTIONS)
    with_optional = expected + [OPTIONAL_ENABLEMENT_SECTION]
    issues: list[str] = []
    if names not in (expected, with_optional):
        issues.append(
            f"{relative}: ARCH-4 Enablement H3s are {names!r}, expected {expected!r} "
            f"with optional {OPTIONAL_ENABLEMENT_SECTION!r} last"
        )
    contents: dict[str, str] = {}
    for position, (line_index, text) in enumerate(h3):
        next_index = h3[position + 1][0] if position + 1 < len(h3) else end
        content = "\n".join(lines[line_index + 1 : next_index])
        contents[text] = content
        if not content.strip():
            issues.append(f"{relative}: ARCH-4 section {text!r} is empty")
    if POLICY_LINK not in _markdown_link_targets(lines, start, end):
        issues.append(
            f"{relative}: ARCH-4 Enablement must contain a Markdown link to {POLICY_LINK}"
        )
    enable = contents.get("Enable", "")
    if not _config_flag(enable, name, "true"):
        issues.append(
            f"{relative}: ARCH-4 Enable must contain [tools.{name}] with enabled = true"
        )
    disable = contents.get("Disable and roll back", "")
    if not _config_flag(disable, name, "false"):
        issues.append(
            f"{relative}: ARCH-4 Disable and roll back must contain [tools.{name}] with enabled = false"
        )
    return issues


def _config_problems(
    expected: list[str], optional: dict[str, bool], config: dict
) -> list[str]:
    issues: list[str] = []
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
        for name, table in tools.items():
            if (
                name in optional
                and not optional[name]
                and isinstance(table, dict)
                and "enabled" in table
            ):
                issues.append(
                    f"config.toml: ARCH-3 [tools.{name}] is required; `enabled` is only for optional tools"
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


def _phase_problems(
    ctx,
    *,
    field: str,
    code: str,
    section: str,
    kernel_method: str,
    optional_startup: bool = False,
) -> list[str]:
    root = ctx.root
    issues: list[str] = []
    owner_code = f"{code.rsplit('-', 1)[0]}-2"
    orders: dict[int, str] = {}
    for step in getattr(ctx.kernel, kernel_method)(ctx, {}):
        orders[step["order"]] = f"kernel {' '.join(step['command']) or '(root)'}"
    manifests: list[tuple[Path, dict]] = []
    for path in sorted((root / "tools").glob("*/tool.toml")):
        relative = path.relative_to(root).as_posix()
        try:
            with path.open("rb") as handle:
                data = tomllib.load(handle)
        except (OSError, tomllib.TOMLDecodeError):
            continue
        if not isinstance(data, dict):
            continue
        manifests.append((path, data))
        optional = bool(data.get("optional", False))
        for raw in data.get("commands", []):
            if not isinstance(raw, dict) or field not in raw:
                continue
            command_path = tuple(raw.get("path", []))
            label = " ".join(command_path) or "(root)"
            value = raw[field]
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                issues.append(f"{relative}: {code} {field} must be a positive integer")
                continue
            params = raw.get("params", [])
            if isinstance(params, list) and any(
                isinstance(param, dict) and param.get("required") for param in params
            ):
                issues.append(
                    f"{relative}: {code} {field} command {label} must not have required params"
                )
            if bool(raw.get("requires_session", False)):
                issues.append(
                    f"{relative}: {code} {field} command {label} must not require a session"
                )
            if bool(raw.get("mutates", False)) and (
                not optional_startup or optional
            ):
                issues.append(
                    f"{relative}: {code} {field} command {label} must not mutate"
                )
            if value in orders:
                issues.append(
                    f"{relative}: {code} {field} {value} is already used by {orders[value]}"
                )
            else:
                orders[value] = f"{relative} {label}"
    for path in sorted((root / "tools").rglob("protocol.toml")):
        relative = path.relative_to(root).as_posix()
        try:
            with path.open("rb") as handle:
                data = tomllib.load(handle)
        except (OSError, tomllib.TOMLDecodeError):
            continue
        for raw in data.get("commands", []):
            if isinstance(raw, dict) and field in raw:
                issues.append(
                    f"{relative}: {code} {field} is only allowed on tool.toml commands"
                )
    for path, data in manifests:
        if not any(
            isinstance(raw, dict) and field in raw for raw in data.get("commands", [])
        ):
            continue
        name = str(data.get("name") or path.parent.name)
        readme = path.parent / "README.md"
        try:
            lines = readme.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        if not any(level == 2 and text == section for _, level, text in _headings(lines)):
            issues.append(
                f"tools/{name}/README.md: {owner_code} a tool declaring {field[:-6]} commands needs a `## {section}` section"
            )
    for step in getattr(ctx.kernel, kernel_method)(ctx, {}):
        owner = step["owner"].split("#", 1)[0]
        try:
            lines = (root / owner).read_text(encoding="utf-8").splitlines()
        except OSError:
            issues.append(
                f"{owner}: {owner_code} a kernel {field[:-6]} step owner document cannot be read"
            )
            continue
        if not any(level == 2 and text == section for _, level, text in _headings(lines)):
            issues.append(
                f"{owner}: {owner_code} a kernel {field[:-6]} step owner document needs a `## {section}` section"
            )
    return issues


def _startup_problems(ctx) -> list[str]:
    return _phase_problems(
        ctx,
        field="startup_order",
        code="STARTUP-1",
        section="Start",
        kernel_method="startup_steps",
        optional_startup=True,
    )


def _finish_problems(ctx) -> list[str]:
    return _phase_problems(
        ctx,
        field="finish_order",
        code="FINISH-1",
        section="Finish",
        kernel_method="finish_steps",
    )


def problems(ctx) -> list[str]:
    root = ctx.root
    found, issues = _manifests(root)
    expected = lib.canonical_tool_order(found)
    optional = {name: flag for name, (_, flag) in found.items()}
    issues.extend(_tool_table_problems(found, expected, root))
    issues.extend(_owner_document_problems(root))
    issues.extend(_config_problems(expected, optional, ctx.config))
    issues.extend(_startup_problems(ctx))
    issues.extend(_finish_problems(ctx))
    for name, (_, optional) in sorted(found.items()):
        readme = root / "tools" / name / "README.md"
        if not readme.is_file():
            continue
        if optional:
            issues.extend(_enablement_problems(name, readme))
            continue
        try:
            lines = readme.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        if _enablement_h2s(lines):
            issues.append(
                f"tools/{name}/README.md: ARCH-4 non-optional tools must not declare `## Enablement`"
            )
    return issues
