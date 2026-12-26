"""Cross-area contract for the workspace session registry."""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import lib


def problems(ctx) -> list[str]:
    """Return registry problems; the single row/order implementation lives in lib."""
    return lib.session_ledger_problems(ctx.host)
