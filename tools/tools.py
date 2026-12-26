"""Workspace CLI entry.

This file is the production process adapter. The root is resolved from this checkout's
location; everything else lives in ``kernel.py`` and is bound to that root.
"""

from __future__ import annotations

import sys
sys.dont_write_bytecode = True
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import kernel  # noqa: E402  (path is prepared above)


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    return kernel.Kernel.from_entry(__file__).run(argv)


if __name__ == "__main__":
    sys.exit(main())
