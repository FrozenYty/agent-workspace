"""cache kind: tool-owned caches, keyed by tool name."""

from __future__ import annotations

import re
import shutil
import sys
sys.dont_write_bytecode = True
from pathlib import Path

import lib

KIND = "cache"
TOOL_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")


def _root(engine) -> Path:
    return engine.kind_dir(engine.kind(KIND))


def _size(path: Path) -> int:
    total = 0
    for child in path.rglob("*"):
        if child.is_file():
            total += child.stat().st_size
    return total


def _human(size: int) -> str:
    if size < 1024:
        return f"{size} B"
    if size < 1024 * 1024:
        return f"{size / 1024:.1f} KB"
    return f"{size / (1024 * 1024):.1f} MB"


def scan(engine) -> list[dict]:
    root = _root(engine)
    if not root.exists():
        return []
    items: list[dict] = []
    for path in sorted(root.iterdir()):
        if path.is_dir():
            items.append({"key": path.name, "path": path, "size": _size(path)})
    return items


def view(engine) -> list[str]:
    return [f"  {item['key']}  {_human(item['size'])}" for item in scan(engine)]


def index_rows(engine) -> list[dict]:
    return []


def handle(engine, verb: str, argv: list[str]) -> int:
    if verb != "clean":
        raise lib.UsageError(f"tmp cache: unknown command {verb!r}")
    all_flag = "--all" in argv
    tools = [value for value in argv if not value.startswith("--")]
    if all_flag and tools:
        raise lib.UsageError("tmp cache clean: choose a tool or --all, not both")
    root = _root(engine)
    if all_flag:
        if root.exists():
            shutil.rmtree(root)
        print("tmp: cache cleared")
        return 0
    if len(tools) != 1:
        raise lib.UsageError("tmp cache clean: provide one tool name or --all")
    tool = tools[0]
    if not TOOL_RE.match(tool):
        raise lib.UsageError("tmp cache clean: invalid tool name")
    path = root / tool
    if not path.exists():
        raise lib.UsageError(f"tmp cache clean: no cache for {tool!r}")
    shutil.rmtree(path)
    print(f"tmp: cleaned {tool}")
    return 0


def problems(engine) -> list[str]:
    root = _root(engine)
    if not root.exists():
        return []
    problems: list[str] = []
    for path in sorted(root.iterdir()):
        if path.is_file():
            problems.append(f"tmp/{KIND}/{path.name}: PLACE-1 tool caches must be directories")
            continue
        if not TOOL_RE.match(path.name):
            problems.append(f"tmp/{KIND}/{path.name}: SHAPE-1 invalid tool name")
    return problems
