"""Relative-link contract for authored Markdown pages."""

from __future__ import annotations

import re
from pathlib import Path

import lib

LINK = re.compile(r"\[[^\]]*\]\(([^)]+)\)")


def _pages() -> list[Path]:
    pages = [lib.ROOT / "README.md", lib.ROOT / "AGENTS.md"]
    pages.extend(sorted((lib.ROOT / "docs").rglob("*.md")))
    pages.extend(sorted((lib.ROOT / "tools").rglob("README.md")))
    return [page for page in pages if page.exists()]


def _link_problems(page: Path) -> list[str]:
    problems: list[str] = []
    where = page.relative_to(lib.ROOT).as_posix()
    text = page.read_text(encoding="utf-8", errors="replace")
    for target in LINK.findall(text):
        target = target.strip().strip("<>")
        if not target or target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        raw = target.split("#", 1)[0]
        if not raw:
            continue
        if raw.startswith(("/", "\\")):
            problems.append(f"{where}: LINK-1 absolute link {target!r}")
            continue
        candidate = (page.parent / raw).resolve()
        try:
            candidate.relative_to(lib.ROOT.resolve())
        except ValueError:
            problems.append(f"{where}: LINK-1 link escapes the repository: {target}")
            continue
        if not candidate.exists():
            problems.append(f"{where}: LINK-2 link target is missing: {target}")
    return problems


def problems() -> list[str]:
    found: list[str] = []
    for page in _pages():
        found.extend(_link_problems(page))
    return found
