"""Memory entry model: fields, structured body, lifecycle, validation."""

from __future__ import annotations

import re
import sys
sys.dont_write_bytecode = True
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

import lib


@dataclass(frozen=True)
class Paths:
    """Workspace locations owned by memory, resolved from one root at call time."""

    area: Path
    entries: Path
    uses: Path
    recalls: Path
    index: Path
    retired: Path


def paths(root: Path) -> Paths:
    area = Path(root) / ".agents" / "memory"
    return Paths(
        area=area,
        entries=area / "entries",
        uses=area / "uses.md",
        recalls=area / "recalls",
        index=area / "index.md",
        retired=area / "retired.md",
    )


FIELDS = (
    "kinds",
    "primary_kind",
    "status",
    "source",
    "triggers",
    "verified_on",
    "verified_by",
    "retired_on",
    "retired_reason",
)
STATUSES = ("candidate", "verified", "retired")
RESERVED_SECTIONS = ("Prevents", "Former claim", "Evidence", "Related")
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)+$")
H1_RE = re.compile(r"^# (.+) — (\d{4}-\d{2}-\d{2})$")
SESSION_RE = re.compile(r"^session-[A-Za-z0-9][A-Za-z0-9._-]*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PREVENTS_RE = re.compile(r"^(?:\*\*)?Prevents:(?:\*\*)?\s*(.*)$")
FORMER_RE = re.compile(r"^(?:\*\*)?Former claim:(?:\*\*)?\s*(.*)$")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")


def today(engine) -> date:
    return engine.host.clock.today()


def parse_date(value: str) -> date:
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError as exc:
        raise lib.UsageError(f"date {value!r} must be YYYY-MM-DD") from exc


def parse_kinds(value: str | None) -> list[str]:
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def parse_triggers(value: str | None) -> list[str]:
    if not value:
        return []
    return [item.strip() for item in value.split("|") if item.strip()]


def scan_all(engine) -> tuple[list[dict], list[str]]:
    fs = engine.fs
    entries = engine.paths.entries
    if not fs.exists(entries):
        return [], []
    records: list[dict] = []
    problems: list[str] = []
    for path in sorted(fs.list_dir(entries)):
        if path.suffix != ".md":
            continue
        try:
            fields, body = lib.parse_markdown(fs.read_text(path))
            records.append(
                {
                    "path": path,
                    "name": path.stem,
                    "fm": fields,
                    "body": body,
                    "title": title_of(body),
                }
            )
        except lib.WorkspaceError as exc:
            problems.append(f"{path.name}: PARSE-1 {exc}")
    return records, problems


def load_all(engine) -> list[dict]:
    records, problems = scan_all(engine)
    if problems:
        raise lib.UsageError(problems[0])
    return records


def title_of(body: str) -> str:
    for line in body.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return ""


def h1_of(entry: dict) -> str:
    return title_of(entry["body"])


def h1_parts(entry: dict) -> tuple[str, str | None]:
    match = H1_RE.match("# " + h1_of(entry))
    return (match.group(1), match.group(2)) if match else ("", None)


def body_parts(body: str) -> dict:
    """Split a memory body into Prevents, ordered H2 sections, and Former claim."""
    lines = body.splitlines()
    h1 = ""
    prevents = None
    former_claim = None
    sections: list[dict] = []
    loose: list[str] = []
    current: dict | None = None
    fence: str | None = None
    in_footer = False
    first_content = True
    for line in lines:
        match = FENCE_RE.match(line)
        if match:
            marker = match.group(1)
            if fence is None:
                fence = marker[0] * len(marker)
            elif line.strip().startswith(fence):
                fence = None
            if current is not None and not in_footer:
                current["lines"].append(line)
            elif not in_footer and first_content:
                loose.append(line)
            first_content = False
            continue
        if fence is not None:
            if current is not None and not in_footer:
                current["lines"].append(line)
            continue
        stripped = line.strip()
        if not stripped:
            if current is not None and not in_footer:
                current["lines"].append("")
            continue
        if first_content and line.startswith("# "):
            h1 = line[2:].strip()
            first_content = False
            continue
        first_content = False
        if line.startswith("## "):
            if in_footer:
                loose.append(line)
                continue
            name = line[3:].strip()
            current = {"name": name, "lines": []}
            sections.append(current)
            in_footer = False
            continue
        if stripped.startswith("#"):
            loose.append(line)
            continue
        if in_footer:
            loose.append(line)
            continue
        if current is None:
            prevents_match = PREVENTS_RE.match(stripped)
            if prevents_match is not None and prevents is None:
                prevents = prevents_match.group(1).strip()
                continue
            loose.append(line)
            continue
        former_match = FORMER_RE.match(stripped)
        if former_match is not None and former_claim is None:
            former_claim = former_match.group(1).strip()
            in_footer = True
            continue
        current["lines"].append(line)
    section_map: dict[str, str] = {}
    for item in sections:
        section_map.setdefault(item["name"], "\n".join(item["lines"]).strip())
    return {
        "h1": h1,
        "prevents": prevents,
        "former_claim": former_claim,
        "sections": sections,
        "section_map": section_map,
        "loose": loose,
    }


def former_claim_of(body: str) -> str | None:
    return body_parts(body)["former_claim"]


def section(body: str, label: str) -> str:
    return body_parts(body)["section_map"].get(label, "")


def evidence_text(entry: dict, engine) -> str:
    parts = body_parts(entry["body"])
    primary = entry["fm"].get("primary_kind")
    if not isinstance(primary, str):
        return ""
    kind = engine.kind_map.get(primary)
    if kind is None:
        return ""
    chunks = [parts["section_map"].get(name, "") for name in kind.evidence_sections]
    return "\n\n".join(chunk for chunk in chunks if chunk)


def _link_problems(entry: dict, engine) -> list[str]:
    problems: list[str] = []
    where = entry["path"].name
    fence: str | None = None
    for line in entry["body"].splitlines():
        match = FENCE_RE.match(line)
        if match:
            marker = match.group(1)
            if fence is None:
                fence = marker[0] * len(marker)
            elif line.strip().startswith(fence):
                fence = None
            continue
        if fence is not None:
            continue
        plain = re.sub(r"`[^`]*`", "", line)
        for target in LINK_RE.findall(plain):
            target = target.strip().strip("<>")
            if not target or target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            raw = target.split("#", 1)[0]
            if not raw:
                continue
            if raw.startswith(("/", "\\")):
                problems.append(f"{where}: REF-2 absolute link {target!r} is not allowed")
                continue
            candidate = (entry["path"].parent / raw).resolve()
            try:
                candidate.relative_to(engine.root.resolve())
            except ValueError:
                problems.append(f"{where}: REF-2 link escapes the repository: {target}")
                continue
            if not candidate.exists():
                problems.append(f"{where}: REF-2 link target is missing: {target}")
    return problems


def save(entry: dict, engine) -> None:
    entry["body"] = entry["body"].rstrip() + "\n"
    entry["title"] = h1_of(entry)
    engine.fs.write_text_atomic(entry["path"], lib.render_markdown(entry["fm"], entry["body"]))


def find(name: str, engine) -> dict:
    for entry in load_all(engine):
        if entry["name"] == name:
            return entry
    raise lib.UsageError(f"memory: no entry {name!r}")


def set_verified(entry: dict, value: date, session: str) -> None:
    entry["fm"]["status"] = "verified"
    entry["fm"]["verified_on"] = value.isoformat()
    entry["fm"]["verified_by"] = session


def clear_verified(entry: dict) -> None:
    entry["fm"]["verified_on"] = None
    entry["fm"]["verified_by"] = None


def set_retired(entry: dict, value: date, reason: str) -> None:
    entry["fm"]["status"] = "retired"
    entry["fm"]["retired_on"] = value.isoformat()
    entry["fm"]["retired_reason"] = reason


def clear_retired(entry: dict) -> None:
    entry["fm"]["retired_on"] = None
    entry["fm"]["retired_reason"] = None


def problems(entry: dict, engine, due: bool) -> list[str]:
    where = entry["path"].name
    problems: list[str] = []
    fm = entry["fm"]
    body = entry["body"]

    if entry["name"] != entry["path"].stem or not NAME_RE.match(entry["name"]):
        problems.append(f"{where}: PLACE-1 the filename must be a lowercase kebab moment-name")
    extra = set(fm) - set(FIELDS)
    missing = set(FIELDS) - set(fm)
    if extra or missing:
        problems.append(f"{where}: SHAPE-1 fields must be exactly {list(FIELDS)}")
    title, date_value = h1_parts(entry)
    if not title:
        problems.append(f"{where}: SHAPE-2 H1 must read '# <claim> — YYYY-MM-DD'")
    if date_value is None:
        problems.append(f"{where}: SHAPE-2 H1 date must be YYYY-MM-DD")
    else:
        try:
            if parse_date(date_value) > today(engine):
                problems.append(f"{where}: SHAPE-2 H1 date is in the future")
        except lib.UsageError:
            problems.append(f"{where}: SHAPE-3 H1 date must be YYYY-MM-DD")

    kinds = parse_kinds(fm.get("kinds"))
    if not kinds:
        problems.append(f"{where}: SHAPE-1 kinds must not be empty")
    for kind in kinds:
        if kind not in engine.kind_names:
            problems.append(f"{where}: SHAPE-1 unknown kind {kind!r}")
    if kinds != sorted(kinds, key=lambda name: engine.kind_order.get(name, 0)):
        problems.append(f"{where}: SHAPE-1 kinds must follow kind order")
    if len(set(kinds)) != len(kinds):
        problems.append(f"{where}: SHAPE-1 kinds must not repeat")

    primary_value = fm.get("primary_kind")
    primary = primary_value if isinstance(primary_value, str) else None
    if not primary:
        problems.append(f"{where}: SHAPE-1 primary_kind is required")
    elif primary not in engine.kind_names:
        problems.append(f"{where}: SHAPE-1 unknown primary_kind {primary!r}")
    elif primary not in kinds:
        problems.append(f"{where}: SHAPE-1 primary_kind {primary!r} must also be in kinds")

    status = fm.get("status")
    if status not in STATUSES:
        problems.append(f"{where}: SHAPE-1 status must be one of {list(STATUSES)}")
    source = fm.get("source")
    if not source or source not in engine.sources:
        problems.append(f"{where}: REF-1 source {source!r} is not registered")
    triggers = parse_triggers(fm.get("triggers"))
    if not triggers:
        problems.append(f"{where}: SHAPE-1 triggers must not be empty")

    verified_on = fm.get("verified_on")
    verified_by = fm.get("verified_by")
    retired_on = fm.get("retired_on")
    retired_reason = fm.get("retired_reason")
    if status == "candidate":
        if verified_on is not None or verified_by is not None:
            problems.append(f"{where}: BEHAVE-1 candidate cannot carry verification")
        if retired_on is not None or retired_reason is not None:
            problems.append(f"{where}: BEHAVE-1 candidate cannot carry retirement")
    elif status == "verified":
        if verified_on is None or verified_by is None:
            problems.append(f"{where}: BEHAVE-1 verified needs verified_on and verified_by")
        if retired_on is not None or retired_reason is not None:
            problems.append(f"{where}: BEHAVE-1 verified cannot carry retirement")
    elif status == "retired":
        if retired_on is None or retired_reason is None:
            problems.append(f"{where}: BEHAVE-1 retired needs retired_on and retired_reason")
        if (verified_on is None) != (verified_by is None):
            problems.append(f"{where}: BEHAVE-1 retired verification fields must both be set or both null")
    for field in ("verified_on", "retired_on"):
        value = fm.get(field)
        if value is not None and (not isinstance(value, str) or not DATE_RE.match(value)):
            problems.append(f"{where}: SHAPE-1 {field} must be YYYY-MM-DD or null")
        elif value is not None:
            try:
                if parse_date(value) > today(engine):
                    problems.append(f"{where}: SHAPE-1 {field} is in the future")
            except lib.UsageError:
                problems.append(f"{where}: SHAPE-1 {field} must be a valid date")
    if verified_by is not None and not SESSION_RE.match(str(verified_by)):
        problems.append(f"{where}: SHAPE-1 verified_by must be session-...")
    elif verified_by is not None and str(verified_by) not in lib.read_session_ledger(engine.host):
        problems.append(f"{where}: REF-1 verified_by {verified_by!r} is not in the session registry")

    parts = body_parts(body)
    if not parts["h1"] or parts["loose"]:
        if parts["loose"]:
            problems.append(f"{where}: SHAPE-3 body has text outside kind sections")
    if parts["prevents"] is None:
        problems.append(f"{where}: SHAPE-3 a Prevents line is required after the H1")
    elif not parts["prevents"]:
        problems.append(f"{where}: SHAPE-3 Prevents line must not be empty")
    if parts["former_claim"] is not None and not parts["former_claim"]:
        problems.append(f"{where}: SHAPE-3 Former claim line must not be empty")

    if primary and primary in engine.kind_map:
        kind = engine.kind_map[primary]
        actual = [item["name"] for item in parts["sections"]]
        if actual != kind.sections:
            if len(set(actual)) != len(actual):
                problems.append(f"{where}: SHAPE-4 duplicate H2 section")
            reserved = [name for name in actual if name in RESERVED_SECTIONS]
            if reserved:
                problems.append(f"{where}: SHAPE-4 reserved sections are not kind sections: {reserved}")
            problems.append(f"{where}: SHAPE-4 sections must be {kind.sections}, found {actual}")
        for name in kind.sections:
            content = parts["section_map"].get(name, "")
            if not content.strip():
                problems.append(f"{where}: SHAPE-4 section {name!r} must not be empty")
        if "## " in body and not kind.sections:
            problems.append(f"{where}: SHAPE-4 kind has no sections")

        evidence = evidence_text(entry, engine)
        source_adapter = engine.sources.get(source)
        if source_adapter is not None:
            for check in source_adapter.checks:
                if not re.search(check["pattern"], evidence):
                    problems.append(f"{where}: SHAPE-3 {check['message']}")
            if source_adapter.module is not None and hasattr(source_adapter.module, "validate"):
                problems.extend(source_adapter.module.validate(entry, engine) or [])
        if kind.module is not None and hasattr(kind.module, "validate"):
            problems.extend(kind.module.validate(entry, engine) or [])
    else:
        evidence = ""
        source_adapter = engine.sources.get(source)
        if source_adapter is not None:
            for check in source_adapter.checks:
                if not re.search(check["pattern"], evidence):
                    problems.append(f"{where}: SHAPE-3 {check['message']}")

    problems.extend(_link_problems(entry, engine))
    if "<!-- fill:" in body:
        problems.append(f"{where}: SHAPE-3 body contains a fill placeholder")
    size = engine.fs.stat(entry["path"]).size
    maximum = int(engine.config.get("tools", {}).get("memory", {}).get("max_entry_bytes", 0))
    if maximum and size > maximum:
        problems.append(f"{where}: SHAPE-4 entry is {size} bytes; max is {maximum}")

    if status in ("candidate", "verified") and due:
        anchor = verified_on or date_value
        if anchor:
            try:
                age = (today(engine) - parse_date(anchor)).days
            except lib.UsageError:
                age = 0
            review_days = int(engine.config.get("tools", {}).get("memory", {}).get("review_days", 0))
            if age >= review_days:
                problems.append(f"{where}: BEHAVE-2 due for review ({age} >= {review_days} days)")
    return problems
