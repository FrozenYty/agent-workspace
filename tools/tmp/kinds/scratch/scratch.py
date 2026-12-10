"""scratch kind: disposable ID'd work areas."""

from __future__ import annotations

import re
import sys
sys.dont_write_bytecode = True
from datetime import datetime, timezone
from pathlib import Path

import lib

KIND = "scratch"
ID_RE = re.compile(r"^SCR\d{8}T\d{6}Z[0-9A-Z]{4}$")
LABELS = ("What", "Why", "Discard when")


def _flag(argv: list[str], name: str) -> str:
    for index, value in enumerate(argv):
        if value == f"--{name}":
            if index + 1 >= len(argv):
                raise lib.UsageError(f"tmp scratch: --{name} needs a value")
            return argv[index + 1]
    raise lib.UsageError(f"tmp scratch: --{name} is required")


def _root(engine) -> Path:
    return engine.kind_dir(engine.kind(KIND))


def _created(value: str) -> str:
    match = re.match(r"^SCR(\d{8})T(\d{6})Z", value)
    if not match:
        return "?"
    when = datetime.strptime(match.group(1) + match.group(2), "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
    return when.astimezone().isoformat(timespec="minutes")


def _parse_note(path: Path, fs) -> dict:
    text = fs.read_text(path)
    lines = text.splitlines()
    if lines and lines[0].strip() == "---":
        raise lib.UsageError(f"{path.name}: NOTE must not have frontmatter")
    title = next((line[2:].strip() for line in lines if line.startswith("# ")), "")
    found: dict[str, str] = {}
    current: str | None = None
    buffer: list[str] = []
    for line in lines:
        label = None
        for candidate in LABELS:
            if line.startswith(f"**{candidate}:**"):
                label = candidate
                break
        if label is not None:
            if current is not None:
                found[current] = "\n".join(buffer).strip()
            current = label
            buffer = [line.split(":**", 1)[1].strip()]
        elif current is not None:
            buffer.append(line)
    if current is not None:
        found[current] = "\n".join(buffer).strip()
    return {"title": title, "labels": found, "text": text}


def scan(engine) -> list[dict]:
    root = _root(engine)
    if not engine.fs.exists(root):
        return []
    items: list[dict] = []
    for path in sorted(engine.fs.list_dir(root)):
        if path.is_dir() and ID_RE.match(path.name):
            note = path / "NOTE.md"
            try:
                parsed = _parse_note(note, engine.fs) if engine.fs.exists(note) else {"title": path.name, "labels": {}, "text": ""}
            except lib.UsageError:
                parsed = {"title": path.name, "labels": {}, "text": ""}
            items.append({"id": path.name, "path": path, "note": parsed})
    return items


def view(engine) -> list[str]:
    lines: list[str] = []
    for item in scan(engine):
        title = item["note"]["title"] or item["id"]
        lines.append(f"  {item['id']}  {title}  ·  {_created(item['id'])}")
    return lines


def index_rows(engine) -> list[dict]:
    return [
        {
            "id": item["id"],
            "kind": KIND,
            "created": _created(item["id"]),
            "title": item["note"]["title"] or item["id"],
        }
        for item in scan(engine)
    ]


def _note_text(title: str, what: str, why: str, discard_when: str) -> str:
    return (
        f"# {title}\n\n"
        f"**What:** {what}\n\n"
        f"**Why:** {why}\n\n"
        f"**Discard when:** {discard_when}\n"
    )


def handle(engine, verb: str, argv: list[str]) -> int:
    if verb == "new":
        title = _flag(argv, "title").strip()
        what = _flag(argv, "what").strip()
        why = _flag(argv, "why").strip()
        discard_when = _flag(argv, "discard-when").strip()
        if not all((title, what, why, discard_when)):
            raise lib.UsageError("tmp scratch new: every value must be non-empty")
        root = _root(engine)
        engine.fs.mkdir(root)
        for _ in range(100):
            value = lib.new_id("SCR", int(engine.config["ids"]["prefix_length"]), root)
            if not engine.fs.exists(root / value):
                break
        else:
            raise lib.UsageError("tmp scratch new: could not allocate an ID")
        path = root / value
        engine.fs.mkdir(path)
        engine.fs.write_text_atomic(path / "NOTE.md", _note_text(title, what, why, discard_when))
        print(value)
        return 0

    if verb == "discard":
        if len(argv) != 1 or argv[0].startswith("--"):
            raise lib.UsageError("tmp scratch discard: exactly one ID is required")
        value = argv[0]
        if not ID_RE.match(value):
            raise lib.UsageError("tmp scratch discard: invalid scratch ID")
        path = _root(engine) / value
        if not engine.fs.exists(path):
            raise lib.UsageError(f"tmp scratch discard: no entry {value!r}")
        engine.fs.remove(path, recursive=True)
        print(f"tmp: discarded {value}")
        return 0

    raise lib.UsageError(f"tmp scratch: unknown command {verb!r}")


def problems(engine) -> list[str]:
    root = _root(engine)
    if not engine.fs.exists(root):
        return []
    problems: list[str] = []
    for path in sorted(engine.fs.list_dir(root)):
        if path.is_file():
            problems.append(f"tmp/{KIND}/{path.name}: PLACE-1 only entry directories are allowed")
            continue
        if not ID_RE.match(path.name):
            problems.append(f"tmp/{KIND}/{path.name}: SHAPE-1 invalid scratch ID")
            continue
        note_path = path / "NOTE.md"
        if not engine.fs.exists(note_path):
            problems.append(f"tmp/{KIND}/{path.name}: SHAPE-1 NOTE.md is missing")
            continue
        try:
            parsed = _parse_note(note_path, engine.fs)
        except lib.UsageError as exc:
            problems.append(f"tmp/{KIND}/{path.name}: {exc}")
            continue
        if not parsed["title"]:
            problems.append(f"tmp/{KIND}/{path.name}: SHAPE-1 NOTE needs an H1 title")
        for label in LABELS:
            if not parsed["labels"].get(label):
                problems.append(f"tmp/{KIND}/{path.name}: SHAPE-1 NOTE is missing {label!r}")
        if "<!-- fill:" in parsed["text"]:
            problems.append(f"tmp/{KIND}/{path.name}: SHAPE-1 NOTE has a fill placeholder")
        if "\n## " in parsed["text"] or parsed["text"].lstrip().startswith("## "):
            problems.append(f"tmp/{KIND}/{path.name}: SHAPE-1 NOTE must not use H2 sections")
    return problems
