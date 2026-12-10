"""Command entry for the Host tool: probe every host port."""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import lib


def _render(results) -> None:
    header = ("status", "kind", "operation", "detail")
    rows = [(result.status, result.kind, result.operation, result.detail) for result in results]
    widths = [len(header[index]) for index in range(4)]
    for row in rows:
        for index, value in enumerate(row):
            widths[index] = max(widths[index], len(value))
    print("host check")
    print("  " + "  ".join(header[index].ljust(widths[index]) for index in range(4)).rstrip())
    for row in rows:
        print("  " + "  ".join(row[index].ljust(widths[index]) for index in range(4)).rstrip())
    problems = sum(1 for result in results if result.status == "fail")
    warnings = sum(1 for result in results if result.status == "warn")
    print(f"host check: {problems} problem(s), {warnings} warning(s)")


def run(ctx, argv: list[str]) -> int:
    if argv:
        raise lib.UsageError("host check: takes no arguments")
    results = ctx.host.check()
    _render(results)
    return 1 if any(result.status == "fail" for result in results) else 0


def check(ctx) -> list[str]:
    return [
        f"host: {result.operation}: {result.detail}"
        for result in ctx.host.check()
        if result.status == "fail"
    ]


HANDLERS = {("check",): run}
