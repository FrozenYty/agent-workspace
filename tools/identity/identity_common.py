"""Shared identity paths, identifiers and timestamp helpers."""

from __future__ import annotations

import re
from pathlib import Path

import lib

ID_RE = re.compile(r"^(?P<prefix>[A-Z]{3})(?P<stamp>\d{8}T\d{6}Z)(?P<suffix>[0-9A-Z]{4})$")
ROLE_RE = re.compile(r"^PER\d{8}T\d{6}Z[0-9A-Z]{4}$")
TENURE_RE = re.compile(r"^TEN\d{8}T\d{6}Z[0-9A-Z]{4}$")
HANDOFF_RE = re.compile(r"^HND\d{8}T\d{6}Z[0-9A-Z]{4}$")
FILL = "<!-- fill:"


def identity_dir(ctx) -> Path:
    return ctx.root / ".agents" / "identity"


def roles_dir(ctx) -> Path:
    return identity_dir(ctx) / "roles"


def tenures_dir(ctx) -> Path:
    return identity_dir(ctx) / "tenures"


def current_view(ctx) -> Path:
    return identity_dir(ctx) / "current.md"


def history_view(ctx) -> Path:
    return identity_dir(ctx) / "history.md"


def kinds_dir(ctx) -> Path:
    return ctx.root / "tools" / "identity" / "kinds"


def protocol_path(ctx) -> Path:
    return ctx.root / "tools" / "identity" / "protocol.toml"


def created(value: str) -> str:
    return lib.view_id_stamp(value)


def history_days(config: dict) -> int:
    value = config.get("tools", {}).get("identity", {}).get("history_days", 30)
    try:
        days = int(value)
    except (TypeError, ValueError):
        return 30
    return days if days > 0 else 30
