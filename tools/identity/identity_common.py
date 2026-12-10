"""Shared identity paths, identifiers and timestamp helpers."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path

import lib

IDENTITY_DIR = lib.ROOT / ".agents" / "identity"
ENTRIES = IDENTITY_DIR / "entries"
LEASES = IDENTITY_DIR / "leases"
CURRENT = IDENTITY_DIR / "current.md"
HISTORY = IDENTITY_DIR / "history.md"
KINDS_DIR = Path(__file__).resolve().parent / "kinds"
LEASE_SCHEMA = Path(__file__).resolve().parent / "lease.toml"

ID_RE = re.compile(r"^(?P<prefix>[A-Z]{3})(?P<stamp>\d{8}T\d{6}Z)(?P<suffix>[0-9A-Z]{4})$")
LEASE_RE = re.compile(r"^LSE\d{8}T\d{6}Z[0-9A-Z]{4}$")
SESSION_RE = re.compile(r"^session-[A-Za-z0-9][A-Za-z0-9._-]*$")
SUC_RE = re.compile(r"^SUC\d{8}T\d{6}Z[0-9A-Z]{4}$")
FILL = "<!-- fill:"


def created(value: str) -> str:
    match = ID_RE.match(value) or LEASE_RE.match(value)
    if not match:
        return "?"
    stamp = match.group(2) if match.re is ID_RE else value[3:19]
    try:
        when = datetime.strptime(stamp, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return "?"
    return when.astimezone().isoformat(timespec="minutes")


def history_days(config: dict) -> int:
    value = config.get("tools", {}).get("identity", {}).get("history_days", 30)
    try:
        days = int(value)
    except (TypeError, ValueError):
        return 30
    return days if days > 0 else 30
