"""Skills area: portable, self-contained method packages."""

from __future__ import annotations

import re
from pathlib import Path

import lib

SKILLS = lib.ROOT / ".agents" / "skills"
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
RESOURCE_DIRS = {"references", "scripts", "assets"}
FILL = "<!-- fill:"
REQUIRED = ["When to use", "When not to use", "Before you start", "Method", "Done when", "Failure modes"]
OPTIONAL = ["Rework and escalation", "Example", "Resources"]


def _section(body: str, name: str) -> str:
    lines = body.splitlines()
    found: list[str] = []
    active = False
    for line in lines:
        if line.startswith("## "):
            active = line[3:].strip() == name
            continue
        if active:
            found.append(line)
    return "\n".join(found).strip()


def _headings(body: str) -> list[str]:
    return [line[3:].strip() for line in body.splitlines() if line.startswith("## ")]


def _body_problems(body: str) -> list[str]:
    problems: list[str] = []
    h1 = [line for line in body.splitlines() if line.startswith("# ")]
    if len(h1) != 1:
        problems.append("SKILL-9 exactly one H1 is required")
    headings = _headings(body)
    if len(headings) != len(set(headings)):
        problems.append("SKILL-10 duplicate H2 section")
    for name in REQUIRED:
        if name not in headings:
            problems.append(f"SKILL-10 missing required section {name!r}")
    for name in headings:
        if name not in REQUIRED and name not in OPTIONAL:
            problems.append(f"SKILL-11 unknown section {name!r}")
    required_indices = [headings.index(name) for name in REQUIRED if name in headings]
    if required_indices != sorted(required_indices):
        problems.append("SKILL-10 required sections are out of order")
    if "Before you start" in headings and "Method" in headings:
        if headings.index("Before you start") > headings.index("Method"):
            problems.append("SKILL-11 Before you start must precede Method")
    if "Example" in headings and "Failure modes" in headings:
        if headings.index("Example") < headings.index("Failure modes"):
            problems.append("SKILL-11 Example must follow Failure modes")
    if "Rework and escalation" in headings:
        if "Method" not in headings or headings.index("Rework and escalation") < headings.index("Method"):
            problems.append("SKILL-11 Rework and escalation must follow Method")
        if "Done when" not in headings or headings.index("Rework and escalation") > headings.index("Done when"):
            problems.append("SKILL-11 Rework and escalation must precede Done when")
    if "Resources" in headings and headings[-1] != "Resources":
        problems.append("SKILL-11 Resources must be the last section")
    lines = body.splitlines()
    h1_index = next((index for index, line in enumerate(lines) if line.startswith("# ")), None)
    if h1_index is not None:
        first_h2 = next((index for index, line in enumerate(lines) if line.startswith("## ")), len(lines))
        intro = [line for line in lines[h1_index + 1 : first_h2] if line.strip()]
        if not intro:
            problems.append("SKILL-9 a non-empty intro paragraph is required after the H1")
    if FILL in body:
        problems.append("SKILL-16 the body contains a fill placeholder")
    if not lib.is_english(body):
        problems.append("SKILL-15 the body is not English")
    method = _section(body, "Method")
    steps = [line for line in method.splitlines() if re.match(r"^\d+\.\s", line.strip())]
    if len(steps) < 2:
        problems.append("SKILL-12 Method needs at least two numbered steps")
    done = _section(body, "Done when")
    if not any(line.strip().startswith("- ") for line in done.splitlines()):
        problems.append("SKILL-13 Done when needs at least one bullet")
    failure = _section(body, "Failure modes")
    if not any(line.strip().startswith("- ") for line in failure.splitlines()):
        problems.append("SKILL-14 Failure modes needs at least one bullet")
    return problems


def _h3_problems(body: str) -> list[str]:
    problems: list[str] = []
    current = None
    for line in body.splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
        elif line.startswith("### ") and current not in ("Method", "Resources"):
            problems.append("SKILL-19 H3 is allowed only inside Method or Resources")
    return problems


def _resource_problems(skill_dir: Path, body: str) -> list[str]:
    files: list[str] = []
    for directory in RESOURCE_DIRS:
        root = skill_dir / directory
        if root.exists():
            for path in root.rglob("*"):
                if path.is_file():
                    files.append(path.relative_to(skill_dir).as_posix())
    if not files:
        return []
    problems: list[str] = []
    resources = _section(body, "Resources")
    if not resources:
        return ["SKILL-18 resource files require a Resources section"]
    rows = [line.strip() for line in resources.splitlines() if line.strip().startswith("|")]
    if not rows:
        return ["SKILL-18 Resources must be a markdown table"]
    header = [cell.strip().lower() for cell in rows[0].strip("|").split("|")]
    if len(header) < 2 or header[0] != "resource" or header[1] != "use when":
        problems.append("SKILL-18 Resources table header must be 'Resource | Use when'")
    listed: set[str] = set()
    for row in rows[1:]:
        cells = [cell.strip() for cell in row.strip("|").split("|")]
        if not cells:
            continue
        if all(set(cell) <= {"-", ":", " "} for cell in cells):
            continue
        value = cells[0].strip("`").strip()
        if value:
            listed.add(value)
    for name in files:
        if name not in listed:
            problems.append(f"SKILL-18 resource {name!r} is not listed in the Resources table")
    return problems


def _description_problems(text: str) -> list[str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return []
    try:
        end = lines.index("---", 1)
    except ValueError:
        return []
    for line in lines[1:end]:
        if not line.startswith("description:"):
            continue
        raw = line[len("description:") :].strip()
        if ": " in raw and not (
            (raw.startswith('"') and raw.endswith('"'))
            or (raw.startswith("'") and raw.endswith("'"))
        ):
            return ["SKILL-8 a description containing ': ' must be quoted or use '—'"]
        return []
    return []


def _link_problems(skill_dir: Path, body: str) -> list[str]:
    problems: list[str] = []
    for target in LINK_RE.findall(body):
        target = target.strip()
        if target.startswith(("#", "http://", "https://", "mailto:")):
            continue
        raw = target.split("#", 1)[0]
        if not raw:
            continue
        if raw.startswith(("/", "\\")):
            problems.append(f"SKILL-17 absolute link is not portable: {target}")
            continue
        candidate = (skill_dir / raw).resolve()
        try:
            candidate.relative_to(skill_dir.resolve())
        except ValueError:
            problems.append(f"SKILL-17 link escapes the skill directory: {target}")
            continue
        if not candidate.exists():
            problems.append(f"SKILL-17 link target does not exist: {target}")
    return problems


def problems() -> list[str]:
    if not SKILLS.exists():
        return []
    found: list[str] = []
    for entry in sorted(SKILLS.iterdir()):
        if not entry.is_dir():
            found.append(f".agents/skills/{entry.name}: SKILL-2 files are not allowed at the skills root")
            continue
        name = entry.name
        if not NAME_RE.match(name) or len(name) > 64:
            found.append(f".agents/skills/{name}: SKILL-3 invalid skill directory name")
        skill_file = entry / "SKILL.md"
        if not skill_file.exists():
            found.append(f".agents/skills/{name}: SKILL-3 SKILL.md is missing")
            continue
        for child in sorted(entry.iterdir()):
            if child.name != "SKILL.md" and not (child.is_dir() and child.name in RESOURCE_DIRS):
                found.append(f".agents/skills/{name}/{child.name}: SKILL-2 unexpected entry")
        nested = [path for path in entry.rglob("SKILL.md") if path != skill_file]
        if nested:
            found.append(f".agents/skills/{name}: SKILL-4 nested SKILL.md is not allowed")
        source = skill_file.read_text(encoding="utf-8")
        try:
            fields, body = lib.parse_markdown(source)
        except lib.WorkspaceError as exc:
            found.append(f".agents/skills/{name}/SKILL.md: SKILL-5 {exc}")
            continue
        if "name" not in fields or "description" not in fields:
            found.append(f".agents/skills/{name}/SKILL.md: SKILL-6 frontmatter requires name and description")
        if fields.get("name") != name:
            found.append(f".agents/skills/{name}/SKILL.md: SKILL-7 name must match the directory")
        description = fields.get("description")
        if not isinstance(description, str) or not description.strip():
            found.append(f".agents/skills/{name}/SKILL.md: SKILL-8 description is required")
        elif len(description) > 1024:
            found.append(f".agents/skills/{name}/SKILL.md: SKILL-8 description exceeds 1024 characters")
        for problem in _description_problems(source):
            found.append(f".agents/skills/{name}/SKILL.md: {problem}")
        for problem in _body_problems(body):
            found.append(f".agents/skills/{name}/SKILL.md: {problem}")
        for problem in _h3_problems(body):
            found.append(f".agents/skills/{name}/SKILL.md: {problem}")
        for problem in _resource_problems(entry, body):
            found.append(f".agents/skills/{name}/SKILL.md: {problem}")
        for problem in _link_problems(entry, body):
            found.append(f".agents/skills/{name}/SKILL.md: {problem}")
    return found
