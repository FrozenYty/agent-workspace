"""Memory entry model: fields, body, lifecycle, validation."""

from __future__ import annotations

import re
import sys
sys.dont_write_bytecode = True
from datetime import date, datetime
from pathlib import Path

import lib

AREA = lib.ROOT / ".agents" / "memory"
ENTRIES = AREA / "entries"
USES = AREA / "uses.md"
INDEX = AREA / "index.md"
RETIRED_VIEW = AREA / "retired.md"

FIELDS = (
    "kinds",
    "status",
    "source",
    "triggers",
    "verified_on",
    "verified_by",
    "retired_on",
    "retired_reason",
)
STATUSES = ("candidate", "verified", "retired")
LABELS = ("Prevents", "When", "Why", "Do")
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)+$")
H1_RE = re.compile(r"^# (.+) — (\d{4}-\d{2}-\d{2})$")
SESSION_RE = re.compile(r"^session-[A-Za-z0-9][A-Za-z0-9._-]*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
LIST_MARKER = re.compile(r"^[-*+]\s+")
EVIDENCE_RE = re.compile(r"^(?:\*\*)?Evidence:(?:\*\*)?\s+(.+)$")


def today() -> date:
    return lib.host().clock.today()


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


def scan_all() -> tuple[list[dict], list[str]]:
    fs = lib.host().fs
    if not fs.exists(ENTRIES):
        return [], []
    records: list[dict] = []
    problems: list[str] = []
    for path in sorted(fs.list_dir(ENTRIES)):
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


def load_all() -> list[dict]:
    records, problems = scan_all()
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


def save(entry: dict) -> None:
    entry["body"] = entry["body"].rstrip() + "\n"
    entry["title"] = h1_of(entry)
    lib.host().fs.write_text_atomic(entry["path"], lib.render_markdown(entry["fm"], entry["body"]))


def find(name: str) -> dict:
    for entry in load_all():
        if entry["name"] == name:
            return entry
    raise lib.UsageError(f"memory: no entry {name!r}")


def section(body: str, label: str) -> str:
    found = lib.sections(body)
    return found.get(label, "")


def _plain_line(line: str) -> str:
    """Strip an optional Markdown list marker from one line."""
    return LIST_MARKER.sub("", line.lstrip(), count=1)


def _ends_labeled_block(plain: str) -> bool:
    return plain.startswith(("Former claim:", "**Former claim:**", "Evidence:", "**Evidence:**"))


def labels(body: str) -> dict[str, str]:
    found: dict[str, str] = {}
    current: str | None = None
    buffer: list[str] = []
    for line in body.splitlines():
        plain = _plain_line(line)
        matched = None
        for label in LABELS:
            prefix = f"**{label}:**"
            if plain.startswith(prefix):
                matched = (label, prefix)
                break
        if matched is not None:
            label, prefix = matched
            if current is not None:
                found[current] = "\n".join(buffer).strip()
            current = label
            buffer = [plain[len(prefix) :].strip()]
        elif _ends_labeled_block(plain):
            if current is not None:
                found[current] = "\n".join(buffer).strip()
            current = None
            buffer = []
        elif current is not None:
            buffer.append(line)
    if current is not None:
        found[current] = "\n".join(buffer).strip()
    return found


def evidence_of(body: str) -> str | None:
    lines = [line for line in body.splitlines() if line.strip()]
    if not lines:
        return None
    last = _plain_line(lines[-1]).strip()
    match = EVIDENCE_RE.match(last)
    if not match:
        return None
    value = match.group(1).strip()
    return value or None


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
            if parse_date(date_value) > today():
                problems.append(f"{where}: SHAPE-2 H1 date is in the future")
        except lib.UsageError:
            problems.append(f"{where}: SHAPE-2 H1 date must be YYYY-MM-DD")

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
    for kind_name in kinds:
        adapter = engine.kind_map.get(kind_name)
        if adapter is not None and adapter.module is not None and hasattr(adapter.module, "validate"):
            problems.extend(adapter.module.validate(entry, engine) or [])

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
                if parse_date(value) > today():
                    problems.append(f"{where}: SHAPE-1 {field} is in the future")
            except lib.UsageError:
                problems.append(f"{where}: SHAPE-1 {field} must be a valid date")
    if verified_by is not None and not SESSION_RE.match(str(verified_by)):
        problems.append(f"{where}: SHAPE-1 verified_by must be session-...")

    evidence = evidence_of(body)
    if evidence is None:
        problems.append(f"{where}: SHAPE-3 Evidence must be the last single line")
    else:
        source_adapter = engine.sources.get(source)
        if source_adapter is not None:
            for check in source_adapter.checks:
                if not re.search(check["pattern"], evidence):
                    problems.append(f"{where}: SHAPE-3 {check['message']}")
            if source_adapter.module is not None and hasattr(source_adapter.module, "validate"):
                problems.extend(source_adapter.module.validate(entry, engine) or [])

    found = labels(body)
    for label in LABELS:
        if not found.get(label):
            problems.append(f"{where}: SHAPE-3 body is missing {label!r}")
    if "## " in body or "\n|" in body or body.lstrip().startswith("|"):
        problems.append(f"{where}: SHAPE-3 body must not use H2 sections or tables")
    if "<!-- fill:" in body:
        problems.append(f"{where}: SHAPE-3 body contains a fill placeholder")
    size = lib.host().fs.stat(entry["path"]).size
    maximum = int(engine.config.get("tools", {}).get("memory", {}).get("max_entry_bytes", 0))
    if maximum and size > maximum:
        problems.append(f"{where}: SHAPE-4 entry is {size} bytes; max is {maximum}")

    if status in ("candidate", "verified") and due:
        anchor = verified_on or date_value
        if anchor:
            try:
                age = (today() - parse_date(anchor)).days
            except lib.UsageError:
                age = 0
            review_days = int(engine.config.get("tools", {}).get("memory", {}).get("review_days", 0))
            if age >= review_days:
                problems.append(f"{where}: BEHAVE-2 due for review ({age} >= {review_days} days)")
    return problems
