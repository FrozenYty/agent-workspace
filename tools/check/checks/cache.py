"""Cache and bytecode contracts."""

from __future__ import annotations

import os
from pathlib import Path

import lib

CACHE_NAMES = {"__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache", "node_modules"}
SKIP_TREES = {".git", "tmp"}


def problems() -> list[str]:
    found: list[str] = []
    for current, directories, files in os.walk(lib.ROOT):
        directories[:] = [name for name in directories if name not in SKIP_TREES]
        here = Path(current)
        if here.name in CACHE_NAMES:
            found.append(f"{here.relative_to(lib.ROOT).as_posix()}: CACHE-1 tool caches belong under tmp/cache")
            directories[:] = []
            continue
        for name in files:
            if name.endswith(".pyc"):
                found.append(f"{(here / name).relative_to(lib.ROOT).as_posix()}: CACHE-1 bytecode belongs nowhere")
    return found
