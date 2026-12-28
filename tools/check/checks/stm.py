"""State-transition matrices: structure and agreement with protocol manifests."""

from __future__ import annotations

import re
import sys
sys.dont_write_bytecode = True
import tomllib
from pathlib import Path

import lib
from checks import protocols

TERMINAL_RE = re.compile(r"\s+\((?:initial|terminal)\)\s*$")


def _table(text: str) -> tuple[dict[str, str], list[list[str]]]:
    lines = text.splitlines()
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
    if matrix_index is None:
        return header, []
    rows: list[list[str]] = []
    for line in lines[matrix_index + 1 :]:
        if line.startswith("## "):
            break
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if all(set(cell) <= {"-", ":", " "} for cell in cells):
            continue
        rows.append(cells)
    return header, rows


def _matrix_labels(rows: list[list[str]]) -> tuple[list[str], bool, set[str]]:
    states: list[str] = []
    initial_label = False
    terminal_labels: set[str] = set()
    for row in rows[1:]:
        label = row[0]
        if "(initial)" in label:
            initial_label = True
        if "(terminal)" in label:
            terminal_labels.add(label.replace("(terminal)", "").strip())
        states.append(TERMINAL_RE.sub("", label).strip())
    return states, initial_label, terminal_labels


def _matrix_problems(path: Path, root: Path) -> list[str]:
    problems: list[str] = []
    text = path.read_text(encoding="utf-8")
    where = path.relative_to(root).as_posix()
    lines = text.splitlines()
    first = lines[0].strip() if lines else ""
    if not first.startswith("# matrix: "):
        return [f"{where}: STM-3 first line must be '# matrix: <name>'"]
    header, rows = _table(text)
    allowed = {"initial", "parent", "parallel", "invokes", "clear"}
    extra = sorted(set(header) - allowed)
    if extra:
        problems.append(f"{where}: STM-3 unknown header fields {extra}")
    if not header.get("initial"):
        problems.append(f"{where}: STM-3 initial is required")
    headings = [line[3:].strip() for line in lines if line.startswith("## ")]
    for required in ("States", "Events", "Matrix", "Guards", "Invariants"):
        if required not in headings:
            problems.append(f"{where}: STM-3 missing '## {required}'")
    if "Matrix" not in headings or not rows:
        problems.append(f"{where}: STM-3 matrix needs a header and at least one state row")
        return problems
    header_cells = rows[0]
    if not header_cells or "state" not in header_cells[0].lower():
        problems.append(f"{where}: STM-3 matrix first header cell must name the state column")
        return problems
    events = header_cells[1:]
    if not events:
        problems.append(f"{where}: STM-3 matrix needs at least one event column")
    matrix_states: list[str] = []
    for row in rows[1:]:
        if len(row) != len(header_cells):
            problems.append(f"{where}: STM-3 matrix row has {len(row)} cells, expected {len(header_cells)}")
            continue
        label = row[0]
        state = TERMINAL_RE.sub("", label).strip()
        if not state:
            problems.append(f"{where}: STM-3 matrix row has an empty state")
            continue
        matrix_states.append(state)
        if any(not cell for cell in row[1:]):
            problems.append(f"{where}: STM-3 matrix cell is blank in state {state}")
    initial = header.get("initial")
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


def _agreement(path: Path, text: str, manifest: dict, root: Path) -> list[str]:
    problems: list[str] = []
    where = path.relative_to(root).as_posix()
    protocol = manifest.get("protocol")
    if not isinstance(protocol, str):
        return problems
    first = text.splitlines()[0].strip() if text.splitlines() else ""
    if first != f"# matrix: {protocol}":
        problems.append(f"{where}: STM-4 matrix name must be '# matrix: {protocol}'")
    header, rows = _table(text)
    states, initial_label, terminal_labels = _matrix_labels(rows)
    declared = [state.get("name") for state in manifest.get("states", []) if isinstance(state, dict)]
    if set(states) != set(declared):
        problems.append(f"{where}: STM-4 matrix states {sorted(set(states))} do not match manifest states {sorted(set(declared))}")
    initial = manifest.get("initial")
    if header.get("initial") != initial:
        problems.append(f"{where}: STM-4 initial header must match manifest initial {initial!r}")
    if not initial_label or initial not in states:
        problems.append(f"{where}: STM-4 matrix must label the initial state {initial!r}")
    terminal = [name for name in manifest.get("terminal", []) if isinstance(name, str)]
    if terminal_labels != set(terminal):
        problems.append(f"{where}: STM-4 terminal labels {sorted(terminal_labels)} do not match manifest terminal {sorted(set(terminal))}")
    return problems


def _events(path: Path, text: str, manifest: dict, root: Path) -> list[str]:
    problems: list[str] = []
    where = path.relative_to(root).as_posix()
    _, rows = _table(text)
    if not rows:
        return problems
    events = rows[0][1:]
    commands = {command.get("name") for command in manifest.get("commands", []) if isinstance(command, dict)}
    emitted: set[str] = set()
    for command in manifest.get("commands", []):
        if not isinstance(command, dict):
            continue
        values = command.get("emits", [])
        if isinstance(values, list):
            emitted.update(value for value in values if isinstance(value, str))
    subscriptions = {item.get("name") for item in manifest.get("subscribes", []) if isinstance(item, dict)}
    for event in events:
        if event not in commands and event not in emitted and event not in subscriptions:
            problems.append(
                f"{where}: STM-5 event {event!r} is neither a protocol command, an emitted event nor a subscribed event"
            )
    columns = set(events)
    for event in sorted(emitted):
        if event not in columns:
            problems.append(f"{where}: STM-5 emitted event {event!r} has no matrix column")
    return problems


def problems(ctx) -> list[str]:
    root = ctx.root
    found, _ = protocols.discover(ctx)
    problems: list[str] = []
    for item in found:
        path = item["stm"]
        manifest_path = item["manifest"]
        if not path.exists():
            problems.append(f"{path.relative_to(root).as_posix()}: STM-2 stm.md is missing")
            continue
        try:
            with manifest_path.open("rb") as handle:
                manifest = tomllib.load(handle)
        except (OSError, tomllib.TOMLDecodeError):
            continue
        text = path.read_text(encoding="utf-8")
        problems.extend(_matrix_problems(path, root))
        problems.extend(_agreement(path, text, manifest, root))
        problems.extend(_events(path, text, manifest, root))
    return problems
