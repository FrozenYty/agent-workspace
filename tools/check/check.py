"""The check tool: aggregate every tool's checks plus the documentation contract."""

from __future__ import annotations

import os
import re
import sys
sys.dont_write_bytecode = True
import tomllib
from pathlib import Path

import lib

DOCS = lib.ROOT / "docs"
ROOT_FILES = {"README.md", "roadmap.md"}
TYPE_DIRS = {"explanation", "reference", "how-to", "decisions"}
CACHE_NAMES = {"__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache", "node_modules"}
SKIP_TREES = {".git", "tmp"}
ADR_NAME = re.compile(r"^(\d{4})-[a-z0-9-]+\.md$")
ADR_H1 = re.compile(r"^# (\d{4}) — .+$")
ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
STATUSES = {"Accepted", "Proposed", "Superseded", "Deprecated"}
ADR_SECTIONS = ["Context", "Decision", "Rationale", "Consequences", "Revisit when"]


def _docs_problems() -> list[str]:
    problems: list[str] = []
    if not DOCS.exists():
        return ["docs: the directory is missing"]
    for path in DOCS.iterdir():
        if path.is_dir():
            if path.name not in TYPE_DIRS:
                problems.append(f"docs/{path.name}: DECL-1 unknown type directory")
        elif path.name not in ROOT_FILES:
            problems.append(f"docs/{path.name}: DECL-1 stray root file")
    for required in ROOT_FILES:
        if not (DOCS / required).exists():
            problems.append(f"docs/{required}: DECL-1 the orientation page is missing")
    for page in sorted(DOCS.rglob("*.md")):
        relative = page.relative_to(DOCS)
        first = relative.parts[0]
        if first in ROOT_FILES and len(relative.parts) != 1:
            problems.append(f"docs/{relative.as_posix()}: DECL-1 a root page cannot live in a folder")
        if first not in ROOT_FILES and first not in TYPE_DIRS:
            problems.append(f"docs/{relative.as_posix()}: DECL-1 outside a type directory")
        text = page.read_text(encoding="utf-8", errors="replace")
        first_line = text.splitlines()[0] if text.splitlines() else ""
        if not first_line.startswith("# "):
            problems.append(f"docs/{relative.as_posix()}: SHAPE-3 the first line must be an H1")
        if not lib.is_english(text):
            problems.append(f"docs/{relative.as_posix()}: LANG-1 the page is not English")
        if first == "decisions":
            problems.extend(_adr_problems(page, relative))
    return problems


def _adr_problems(page: Path, relative: Path) -> list[str]:
    problems: list[str] = []
    where = f"docs/{relative.as_posix()}"
    name_match = ADR_NAME.match(page.name)
    if not name_match:
        return [f"{where}: DECL-2 ADR files are NNNN-verb-object.md"]
    number = name_match.group(1)
    lines = page.read_text(encoding="utf-8", errors="replace").splitlines()
    heading = next((line for line in lines if line.startswith("# ")), "")
    h1_match = ADR_H1.match(heading)
    if not h1_match:
        problems.append(f"{where}: SHAPE-3 the H1 must read '# NNNN — Title'")
    elif h1_match.group(1) != number:
        problems.append(f"{where}: DECL-2 the H1 number does not match the filename")
    status = None
    date = None
    supersedes: list[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("- **Status:**"):
            status = stripped.split(":**", 1)[1].strip()
        elif stripped.startswith("- **Date:**"):
            date = stripped.split(":**", 1)[1].strip()
        elif stripped.startswith("- **Supersedes:**") or stripped.startswith("- **Superseded by:**"):
            supersedes.extend(re.findall(r"\b(\d{4})\b", stripped))
    if status not in STATUSES:
        problems.append(f"{where}: DECL-2 Status must be one of {sorted(STATUSES)}")
    if not date or not ISO_DATE.match(date):
        problems.append(f"{where}: DECL-2 Date must be YYYY-MM-DD")
    sections = [line[3:].strip() for line in lines if line.startswith("## ")]
    if sections != ADR_SECTIONS:
        problems.append(f"{where}: SHAPE-4 sections must be {ADR_SECTIONS}")
    for reference in supersedes:
        if not any((DOCS / "decisions").glob(f"{reference}-*.md")):
            problems.append(f"{where}: REF-2 supersession target {reference} does not exist")
    return problems


def _cache_problems() -> list[str]:
    problems: list[str] = []
    for current, directories, files in os.walk(lib.ROOT):
        directories[:] = [name for name in directories if name not in SKIP_TREES]
        here = Path(current)
        if here.name in CACHE_NAMES:
            problems.append(f"{here.relative_to(lib.ROOT).as_posix()}: CACHE-1 tool caches belong under tmp/cache")
            directories[:] = []
            continue
        for name in files:
            if name.endswith(".pyc"):
                problems.append(f"{(here / name).relative_to(lib.ROOT).as_posix()}: CACHE-1 bytecode belongs nowhere")
    return problems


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


def _stm_problems() -> list[str]:
    problems: list[str] = []
    tools_root = lib.ROOT / "tools"
    for manifest in sorted(tools_root.glob("*/tool.toml")):
        with manifest.open("rb") as handle:
            data = tomllib.load(handle)
        tool = manifest.parent
        where = f"tools/{tool.name}/tool.toml"
        stm = data.get("stm")
        if stm is None:
            problems.append(f"{where}: STM-1 every tool declares stm")
            continue
        if stm == "none":
            if (tool / "stm.md").exists():
                problems.append(f"{where}: STM-1 stm = none but stm.md exists")
            continue
        if stm == "stm.md":
            path = tool / "stm.md"
            if not path.exists():
                problems.append(f"{where}: STM-2 stm.md is missing")
            else:
                problems.extend(_matrix_problems(path))
            continue
        if stm == "protocols":
            protocol_root = tool / "protocols"
            if not protocol_root.exists():
                problems.append(f"{where}: STM-2 protocols directory is missing")
                continue
            for protocol in sorted(protocol_root.iterdir()):
                if not protocol.is_dir():
                    continue
                manifest = protocol / "protocol.toml"
                path = protocol / "stm.md"
                if not manifest.exists():
                    problems.append(f"tools/{tool.name}/protocols/{protocol.name}: STM-2 protocol.toml is missing")
                    continue
                with manifest.open("rb") as handle:
                    protocol_data = tomllib.load(handle)
                if protocol_data.get("stm") != "stm.md":
                    problems.append(f"tools/{tool.name}/protocols/{protocol.name}: STM-2 protocol.toml must declare stm = stm.md")
                if not path.exists():
                    problems.append(f"tools/{tool.name}/protocols/{protocol.name}: STM-2 stm.md is missing")
                else:
                    problems.extend(_matrix_problems(path))
            continue
        problems.append(f"{where}: STM-1 unknown stm value {stm!r}")
    return problems


def run(ctx, argv: list[str]) -> int:
    if argv:
        raise lib.UsageError("check: takes no arguments")
    problems = list(ctx.check_all())
    problems.extend(_docs_problems())
    problems.extend(_cache_problems())
    problems.extend(_stm_problems())
    for problem in problems:
        print(problem)
    print("unverified this run: HIST-1 append-only, HIST-2 no deletion, HIST-3 no renaming (git history is the evidence)")
    if problems:
        print(f"check: {len(problems)} problem(s)")
        return 1
    print("check: 0 problem(s)")
    return 0


HANDLERS = {(): run}
