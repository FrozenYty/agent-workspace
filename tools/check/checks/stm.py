"""State-transition-matrix declarations and structure."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import lib


def _matrix_problems(path: Path) -> list[str]:
    problems: list[str] = []
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    where = path.relative_to(lib.ROOT).as_posix()
    first = lines[0].strip() if lines else ""
    if not first.startswith("# matrix: "):
        return [f"{where}: STM-3 first line must be '# matrix: <name>'"]
    header: dict[str, str] = {}
    matrix_index = None
    in_header = True
    for index, line in enumerate(lines[1:], start=1):
        stripped = line.strip()
        if stripped.startswith("## "):
            in_header = False
            if stripped[3:].strip() == "Matrix":
                matrix_index = index
            continue
        if in_header and ":" in stripped and not stripped.startswith("- "):
            key, value = stripped.split(":", 1)
            header[key.strip()] = value.strip()
    allowed = {"initial", "parent", "parallel", "invokes", "clear"}
    extra = sorted(set(header) - allowed)
    if extra:
        problems.append(f"{where}: STM-3 unknown header fields {extra}")
    initial = header.get("initial")
    if not initial:
        problems.append(f"{where}: STM-3 initial is required")
    headings = [line[3:].strip() for line in lines if line.startswith("## ")]
    for required in ("States", "Events", "Matrix", "Guards", "Invariants"):
        if required not in headings:
            problems.append(f"{where}: STM-3 missing '## {required}'")
    if matrix_index is None:
        problems.append(f"{where}: STM-3 missing '## Matrix'")
        return problems
    table_lines: list[list[str]] = []
    for line in lines[matrix_index + 1 :]:
        if line.startswith("## "):
            break
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if all(set(cell) <= {"-", ":", " "} for cell in cells):
            continue
        table_lines.append(cells)
    if len(table_lines) < 2:
        problems.append(f"{where}: STM-3 matrix needs a header and at least one state row")
        return problems
    header_cells = table_lines[0]
    if not header_cells or "state" not in header_cells[0].lower():
        problems.append(f"{where}: STM-3 matrix first header cell must name the state column")
        return problems
    events = header_cells[1:]
    if not events:
        problems.append(f"{where}: STM-3 matrix needs at least one event column")
    matrix_states: list[str] = []
    for row in table_lines[1:]:
        if len(row) != len(header_cells):
            problems.append(f"{where}: STM-3 matrix row has {len(row)} cells, expected {len(header_cells)}")
            continue
        label = row[0]
        state = re.sub(r"\s+\((?:initial|terminal)\)\s*$", "", label).strip()
        if not state:
            problems.append(f"{where}: STM-3 matrix row has an empty state")
            continue
        matrix_states.append(state)
        if any(not cell for cell in row[1:]):
            problems.append(f"{where}: STM-3 matrix cell is blank in state {state}")
    if initial and initial not in matrix_states:
        problems.append(f"{where}: STM-3 initial state {initial!r} is not a matrix row")

    def bullets(section: str, labelled: bool) -> set[str]:
        found: set[str] = set()
        active = False
        for line in lines:
            if line.startswith("## "):
                active = line[3:].strip() == section
                continue
            if not active:
                continue
            if labelled and line.strip().startswith("- `"):
                body = line.strip()[2:]
                end = body.find("`", 1)
                if end > 0:
                    found.add(body[1:end])
            elif not labelled and line.strip().startswith("- "):
                found.add(line.strip()[2:].strip())
        return found

    state_bullets = bullets("States", labelled=True)
    event_bullets = bullets("Events", labelled=True)
    if state_bullets != set(matrix_states):
        problems.append(f"{where}: STM-3 States bullets do not match the matrix states")
    if event_bullets != set(events):
        problems.append(f"{where}: STM-3 Events bullets do not match the matrix columns")
    if not bullets("Guards", labelled=False):
        problems.append(f"{where}: STM-3 Guards needs at least one explanation")
    if not bullets("Invariants", labelled=False):
        problems.append(f"{where}: STM-3 Invariants needs at least one line")
    return problems


def problems() -> list[str]:
    found: list[str] = []
    tools_root = lib.ROOT / "tools"
    for manifest in sorted(tools_root.glob("*/tool.toml")):
        with manifest.open("rb") as handle:
            data = tomllib.load(handle)
        tool = manifest.parent
        where = f"tools/{tool.name}/tool.toml"
        stm = data.get("stm")
        if stm is None:
            found.append(f"{where}: STM-1 every tool declares stm")
            continue
        if stm == "none":
            if (tool / "stm.md").exists():
                found.append(f"{where}: STM-1 stm = none but stm.md exists")
            continue
        if stm == "stm.md":
            path = tool / "stm.md"
            if not path.exists():
                found.append(f"{where}: STM-2 stm.md is missing")
            else:
                found.extend(_matrix_problems(path))
            continue
        if stm == "protocols":
            protocol_root = tool / "protocols"
            if not protocol_root.exists():
                found.append(f"{where}: STM-2 protocols directory is missing")
                continue
            for protocol in sorted(protocol_root.iterdir()):
                if not protocol.is_dir():
                    continue
                manifest = protocol / "protocol.toml"
                path = protocol / "stm.md"
                if not manifest.exists():
                    found.append(f"tools/{tool.name}/protocols/{protocol.name}: STM-2 protocol.toml is missing")
                    continue
                with manifest.open("rb") as handle:
                    protocol_data = tomllib.load(handle)
                if protocol_data.get("stm") != "stm.md":
                    found.append(f"tools/{tool.name}/protocols/{protocol.name}: STM-2 protocol.toml must declare stm = stm.md")
                if not path.exists():
                    found.append(f"tools/{tool.name}/protocols/{protocol.name}: STM-2 stm.md is missing")
                else:
                    found.extend(_matrix_problems(path))
            continue
        found.append(f"{where}: STM-1 unknown stm value {stm!r}")
    return found
