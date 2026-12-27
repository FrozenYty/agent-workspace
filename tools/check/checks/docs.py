"""Documentation layout and ADR contracts."""

from __future__ import annotations

import re
from pathlib import Path

import lib

ROOT_FILES = {"README.md", "roadmap.md"}
TYPE_DIRS = {"explanation", "reference", "how-to", "decisions"}
ADR_NAME = re.compile(r"^(\d{4})-[a-z0-9-]+\.md$")
ADR_H1 = re.compile(r"^# (\d{4}) — .+$")
ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SUBJECT_NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
STATUSES = {"Accepted", "Proposed", "Superseded", "Deprecated"}
ADR_SECTIONS = ["Context", "Decision", "Rationale", "Consequences", "Revisit when"]
NUMBERED_H2 = re.compile(r"^## \d+\.")
STARTUP_COMMAND = "python tools/tools.py startup"
FINISH_COMMAND = "python tools/tools.py finish"


def problems(ctx) -> list[str]:
    root = ctx.root
    docs = root / "docs"
    found: list[str] = []
    if not docs.exists():
        return ["docs: the directory is missing"]
    for path in docs.iterdir():
        if path.is_dir():
            if path.name not in TYPE_DIRS:
                found.append(f"docs/{path.name}: DECL-1 unknown type directory")
        elif path.name not in ROOT_FILES:
            found.append(f"docs/{path.name}: DECL-1 stray root file")
    for required in ROOT_FILES:
        if not (docs / required).exists():
            found.append(f"docs/{required}: DECL-1 the orientation page is missing")
    found.extend(_subject_problems(docs))
    for page in sorted(docs.rglob("*.md")):
        relative = page.relative_to(docs)
        first = relative.parts[0]
        if first in ROOT_FILES and len(relative.parts) != 1:
            found.append(f"docs/{relative.as_posix()}: DECL-1 a root page cannot live in a folder")
        if first not in ROOT_FILES and first not in TYPE_DIRS:
            found.append(f"docs/{relative.as_posix()}: DECL-1 outside a type directory")
        if len(relative.parts) > 3:
            found.append(f"docs/{relative.as_posix()}: SUBJ-6 a subject layer cannot nest further")
        text = page.read_text(encoding="utf-8", errors="replace")
        first_line = text.splitlines()[0] if text.splitlines() else ""
        if not first_line.startswith("# "):
            found.append(f"docs/{relative.as_posix()}: SHAPE-3 the first line must be an H1")
        if not lib.is_english(text):
            found.append(f"docs/{relative.as_posix()}: LANG-1 the page is not English")
        if first == "how-to":
            for line in text.splitlines():
                if NUMBERED_H2.match(line):
                    heading = line[3:].strip()
                    found.append(
                        f"docs/{relative.as_posix()}: SHAPE-5 a how-to heading must be unnumbered: "
                        f"{heading}"
                    )
        if first == "decisions":
            found.extend(_adr_problems(page, relative, docs))
    found.extend(_navigation_problems(root))
    found.extend(_startup_route_problems(ctx))
    return found


def _navigation_problems(root: Path) -> list[str]:
    found: list[str] = []
    docs = root / "docs"
    router = docs / "README.md"
    readme = root / "README.md"
    agents = root / "AGENTS.md"
    router_text = router.read_text(encoding="utf-8", errors="replace") if router.exists() else ""
    for page in sorted((docs / "how-to").rglob("*.md")):
        relative = page.relative_to(docs).as_posix()
        if relative not in router_text:
            found.append(
                f"docs/{relative}: ROUTE-1 a how-to page must be named in the docs router"
            )
    if readme.exists() and "docs/README.md" not in readme.read_text(encoding="utf-8", errors="replace"):
        found.append("README.md: ROUTE-2 the root README must link the docs router")
    if agents.exists():
        agents_text = agents.read_text(encoding="utf-8", errors="replace")
        start = _section_text(agents_text, "Start")
        steps = _numbered_steps(start)
        startup_steps = [step for step in steps if STARTUP_COMMAND in step]
        if not startup_steps:
            found.append(
                "AGENTS.md: ROUTE-4 Start must require running `python tools/tools.py startup`"
            )
        elif not any("ascending order" in step.lower() for step in startup_steps):
            found.append(
                "AGENTS.md: ROUTE-4 the Start step for startup must require its ascending order"
            )
        finish = _section_text(agents_text, "Finish")
        finish_steps = [step for step in _numbered_steps(finish) if FINISH_COMMAND in step]
        if not finish_steps:
            found.append(
                "AGENTS.md: ROUTE-5 Finish must require running `python tools/tools.py finish`"
            )
        elif not any("ascending order" in step.lower() for step in finish_steps):
            found.append(
                "AGENTS.md: ROUTE-5 the Finish step for finish must require its ascending order"
            )
    return found


def _section_text(text: str, title: str) -> str:
    match = re.search(rf"(?m)^## {re.escape(title)}[ \t]*$", text)
    if match is None:
        return ""
    rest = text[match.end() :]
    following = re.search(r"(?m)^## ", rest)
    return rest[: following.start()] if following else rest


def _startup_route_problems(ctx) -> list[str]:
    found: list[str] = []
    steps = ctx.kernel.startup_steps(ctx, ctx.tools)
    if not any(step["command"] == ["handbook", "routes"] for step in steps):
        found.append(
            "tools/handbook/tool.toml: ROUTE-3 the generated startup steps must include `handbook routes`"
        )
    return found


def _numbered_steps(text: str) -> list[str]:
    steps: list[str] = []
    current: list[str] | None = None
    for line in text.splitlines():
        match = re.match(r"^\d+\.\s+(.*)$", line)
        if match:
            if current is not None:
                steps.append(" ".join(current))
            current = [match.group(1).strip()]
        elif current is not None and line.strip() and not line.startswith("## "):
            current.append(line.strip())
    if current is not None:
        steps.append(" ".join(current))
    return steps


def _subject_problems(docs: Path) -> list[str]:
    found: list[str] = []
    for type_name in sorted(TYPE_DIRS):
        type_dir = docs / type_name
        if not type_dir.is_dir():
            continue
        for subject in sorted(path for path in type_dir.iterdir() if path.is_dir()):
            where = f"docs/{type_name}/{subject.name}"
            if type_name == "decisions":
                found.append(f"{where}: SUBJ-1 decisions stays flat and numbered")
                continue
            if not SUBJECT_NAME.fullmatch(subject.name):
                found.append(f"{where}: SUBJ-5 a subject name is lowercase-hyphenated")
            pages = sorted(subject.glob("*.md"))
            if len(pages) < 2:
                found.append(f"{where}: SUBJ-2 a subject needs at least two pages")
            if (subject / "README.md").exists() or (subject / "index.md").exists():
                found.append(f"{where}: SUBJ-3 a subject has no README or index")
            if any(path.is_dir() for path in subject.iterdir()):
                found.append(f"{where}: SUBJ-4 a subject has no child directories")
    return found


def _adr_problems(page: Path, relative: Path, docs: Path) -> list[str]:
    found: list[str] = []
    where = f"docs/{relative.as_posix()}"
    name_match = ADR_NAME.match(page.name)
    if not name_match:
        return [f"{where}: DECL-2 ADR files are NNNN-verb-object.md"]
    number = name_match.group(1)
    lines = page.read_text(encoding="utf-8", errors="replace").splitlines()
    heading = next((line for line in lines if line.startswith("# ")), "")
    h1_match = ADR_H1.match(heading)
    if not h1_match:
        found.append(f"{where}: SHAPE-3 the H1 must read '# NNNN — Title'")
    elif h1_match.group(1) != number:
        found.append(f"{where}: DECL-2 the H1 number does not match the filename")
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
        found.append(f"{where}: DECL-2 Status must be one of {sorted(STATUSES)}")
    if not date or not ISO_DATE.match(date):
        found.append(f"{where}: DECL-2 Date must be YYYY-MM-DD")
    sections = [line[3:].strip() for line in lines if line.startswith("## ")]
    if sections != ADR_SECTIONS:
        found.append(f"{where}: SHAPE-4 sections must be {ADR_SECTIONS}")
    for reference in supersedes:
        if not any((docs / "decisions").glob(f"{reference}-*.md")):
            found.append(f"{where}: REF-2 supersession target {reference} does not exist")
    return found
