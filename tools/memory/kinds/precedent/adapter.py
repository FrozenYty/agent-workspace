"""Precedent kind: at least two options must be considered."""

import re

LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")


def _section(body: str, name: str) -> str:
    lines = body.splitlines()
    marker = f"## {name}"
    try:
        start = lines.index(marker)
    except ValueError:
        return ""
    end = len(lines)
    for index in range(start + 1, len(lines)):
        if lines[index].startswith("## "):
            end = index
            break
    return "\n".join(lines[start + 1 : end]).strip()


def validate(entry, engine):
    options = _section(entry["body"], "Options")
    items = [line for line in options.splitlines() if LIST_ITEM.match(line)]
    if len(items) < 2:
        return ["OPTION-1 Options must list at least two considered options"]
    return []
