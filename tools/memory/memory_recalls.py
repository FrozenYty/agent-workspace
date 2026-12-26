"""Session recall checklists: recorded by search, reviewed by tick."""

from __future__ import annotations

import re
import sys
sys.dont_write_bytecode = True

import lib
import memory_entry as entry_mod
import memory_views as views

HEADER = (
    "# Recalls — {session}\n"
    "Session recall checklist; one line per entry shown by `memory search`.\n"
    "`[ ]` unreviewed; `[x]` reviewed (cited or judged unused). Read the full entry before ticking.\n\n"
)
ROW_RE = re.compile(r"^- \[([ xX])\] (\d{4}-\d{2}-\d{2}) — ([a-z0-9]+(?:-[a-z0-9]+)+)$")
H1_RE = re.compile(r"^# Recalls — (session-[A-Za-z0-9][A-Za-z0-9._-]*)$")


def _path(engine, session: str):
    return engine.paths.recalls / f"{session}.md"


def _require_session(session: str) -> None:
    if not entry_mod.SESSION_RE.match(session or ""):
        raise lib.UsageError("memory: session id must match session-...")


def _rows_from_text(text: str) -> list[dict]:
    rows: list[dict] = []
    for line in text.splitlines():
        match = ROW_RE.match(line.strip())
        if not match:
            continue
        rows.append(
            {
                "reviewed": match.group(1).lower() == "x",
                "date": match.group(2),
                "entry": match.group(3),
            }
        )
    return rows


def rows(engine, session: str) -> list[dict]:
    fs = engine.fs
    path = _path(engine, session)
    if not fs.exists(path):
        return []
    return _rows_from_text(fs.read_text(path))


def record(engine, session: str, names: list[str], cited_names: set[str]) -> None:
    if not names:
        return
    _require_session(session)
    fs = engine.fs
    path = _path(engine, session)
    existing = {row["entry"] for row in rows(engine, session)}
    fresh = [name for name in names if name not in existing]
    if not fresh:
        return
    fs.mkdir(engine.paths.recalls)
    text = fs.read_text(path).rstrip() + "\n" if fs.exists(path) else HEADER.format(session=session)
    date_value = entry_mod.today(engine).isoformat()
    for name in fresh:
        mark = "x" if name in cited_names else " "
        text += f"- [{mark}] {date_value} — {name}\n"
    fs.write_text_atomic(path, text)


def tick(engine, session: str, name: str) -> None:
    _require_session(session)
    fs = engine.fs
    path = _path(engine, session)
    if not fs.exists(path):
        return
    lines = fs.read_text(path).splitlines(keepends=True)
    changed = False
    output: list[str] = []
    for line in lines:
        stripped = line.rstrip("\r\n")
        ending = line[len(stripped):]
        match = ROW_RE.match(stripped)
        if match and match.group(3) == name and match.group(1).lower() != "x":
            output.append(f"- [x] {match.group(2)} — {match.group(3)}{ending}")
            changed = True
        else:
            output.append(line)
    if changed:
        fs.write_text_atomic(path, "".join(output))


def pending(engine, entries: list[dict], session: str) -> list[dict]:
    if not entry_mod.SESSION_RE.match(session or ""):
        return []
    rows_now = rows(engine, session)
    if not rows_now:
        return []
    counts, last = views.citation_stats(engine)
    cited = views.cited_by_session(engine, session)
    by_name = {item["name"]: item for item in entries}
    result: list[dict] = []
    seen: set[str] = set()
    for row in rows_now:
        name = row["entry"]
        if row["reviewed"] or name in seen:
            continue
        seen.add(name)
        item = by_name.get(name)
        if item is None or item["fm"].get("status") != "verified" or name in cited:
            continue
        result.append(item)
    result.sort(key=lambda item: views.rank_key(item, counts, last))
    return result


def problems(engine, entries: list[dict]) -> list[str]:
    fs = engine.fs
    recalls = engine.paths.recalls
    if not fs.exists(recalls):
        return []
    try:
        children = fs.list_dir(recalls)
    except OSError:
        return ["memory/recalls: PLACE-1 must be a directory"]
    names = {item["name"] for item in entries}
    sessions = lib.read_session_ledger(engine.host)
    problems: list[str] = []
    for child in sorted(children, key=lambda item: item.name):
        where = f"memory/recalls/{child.name}"
        if not child.is_file() or child.suffix != ".md":
            problems.append(f"{where}: PLACE-1 unknown file in the recall directory")
            continue
        session = child.stem
        if not entry_mod.SESSION_RE.match(session):
            problems.append(f"{where}: SHAPE-1 recall filename must be a session id")
            continue
        if session not in sessions:
            problems.append(f"{where}: REF-1 recall file names an unknown session {session!r}")
        text = fs.read_text(child)
        lines = text.splitlines()
        if not lines or not H1_RE.match(lines[0].strip()) or H1_RE.match(lines[0].strip()).group(1) != session:
            problems.append(f"{where}: SHAPE-1 first line must be '# Recalls — {session}'")
        seen: set[str] = set()
        for number, raw in enumerate(lines, start=1):
            stripped = raw.strip()
            if not stripped.startswith("- ["):
                continue
            match = ROW_RE.match(stripped)
            if not match:
                problems.append(f"{where}: SHAPE-1 line {number} is not a valid recall row")
                continue
            date_value = match.group(2)
            entry = match.group(3)
            try:
                parsed = entry_mod.parse_date(date_value)
            except lib.UsageError:
                problems.append(f"{where}: SHAPE-1 line {number} has an invalid date")
            else:
                if parsed > entry_mod.today(engine):
                    problems.append(f"{where}: SHAPE-1 line {number} date is in the future")
            if entry not in names:
                problems.append(f"{where}: REF-1 line {number} points at missing entry {entry!r}")
            if entry in seen:
                problems.append(f"{where}: SHAPE-1 line {number} repeats entry {entry!r}")
            seen.add(entry)
    return problems
