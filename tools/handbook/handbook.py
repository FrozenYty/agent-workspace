"""The handbook tool: self-registering pages, generated catalog and routes."""

from __future__ import annotations

import sys
sys.dont_write_bytecode = True
from pathlib import Path

HANDBOOK_DIR = Path(__file__).resolve().parent
if str(HANDBOOK_DIR) not in sys.path:
    sys.path.insert(0, str(HANDBOOK_DIR))

import lib
import handbook_index as index_view
import handbook_page as page_format
import handbook_routes as routes_view


def _flag(argv: list[str], name: str, required: bool = True) -> str | None:
    for position, value in enumerate(argv):
        if value == f"--{name}":
            if position + 1 >= len(argv):
                raise lib.UsageError(f"handbook: --{name} needs a value")
            return argv[position + 1]
    if required:
        raise lib.UsageError(f"handbook: --{name} is required")
    return None


def _root_problems(ctx) -> list[str]:
    handbook = page_format.handbook_dir(ctx)
    entries = page_format.entries_dir(ctx)
    if not ctx.host.fs.exists(handbook):
        return []
    allowed = {"index.md", "routes.md", "entries"}
    problems = [
        f"handbook/{path.name}: ROOT-1 unexpected root entry"
        for path in ctx.host.fs.list_dir(handbook)
        if path.name not in allowed
    ]
    if not entries.is_dir():
        problems.append("handbook/entries: ROOT-2 entries directory is missing")
    for name in ("index.md", "routes.md"):
        path = handbook / name
        if ctx.host.fs.exists(path) and not path.is_file():
            problems.append(f"handbook/{name}: ROOT-3 generated file must be a file")
    return problems


def _problems(ctx) -> list[str]:
    found, problems = page_format.pages(ctx)
    problems = _root_problems(ctx) + problems
    problems += routes_view.check(ctx, found)
    problems += index_view.check(ctx, found)
    return problems


def check(ctx) -> list[str]:
    return _problems(ctx)


def _table(pages) -> None:
    rows = routes_view.rows(pages)
    print(f"{'key':16} {'id':28} title")
    for key, page_id, _when in rows:
        page = next((item for item in pages if item.id == page_id), None)
        print(f"{key:16} {page_id:28} {page.title if page else ''}")
    print(f"routes: {len(rows)}")


def _report_problems(problems: list[str], summary: str) -> int:
    for problem in problems:
        print(problem)
    print(summary)
    return 1


def cmd_list(ctx, argv: list[str]) -> int:
    if argv:
        raise lib.UsageError("handbook list: takes no arguments")
    pages, problems = page_format.pages(ctx)
    if problems:
        return _report_problems(
            problems, f"handbook list: {len(problems)} problem(s); nothing listed"
        )
    _table(pages)
    return 0


def cmd_routes(ctx, argv: list[str]) -> int:
    if argv:
        raise lib.UsageError("handbook routes: takes no arguments")
    pages, problems = page_format.pages(ctx)
    if problems:
        return _report_problems(
            problems, f"handbook routes: {len(problems)} problem(s); nothing listed"
        )
    by_id = {page.id: page for page in pages}
    routes = routes_view.rows(pages)
    for key, page_id, when in routes:
        page = by_id.get(page_id)
        page_path = (
            f"{page.path.relative_to(ctx.root).as_posix()}/page.md" if page else "(unknown page)"
        )
        print(f"{key}  {page_id}  {page_path}")
        print(f"  when: {when}")
    print(f"routes: {len(routes)}")
    return 0


def cmd_index(ctx, argv: list[str]) -> int:
    if argv:
        raise lib.UsageError("handbook index: takes no arguments")
    pages, problems = page_format.pages(ctx)
    if problems:
        return _report_problems(
            problems, f"handbook index: {len(problems)} problem(s); nothing written"
        )
    page_format.ensure_entries(ctx)
    routes_view.write(ctx, pages)
    index_view.write(ctx, pages)
    print(f"handbook: index written; {len(pages)} page(s)")
    return 0


def cmd_new(ctx, argv: list[str]) -> int:
    title = _flag(argv, "title")
    key = _flag(argv, "key", required=False)
    when = _flag(argv, "when", required=False)
    page = page_format.create(ctx, title or "", key, when)
    pages, _problems = page_format.pages(ctx)
    routes_view.write(ctx, pages)
    index_view.write(ctx, pages)
    print(f"handbook: created {page.path.relative_to(ctx.root).as_posix()}")
    return 0


def _find_page(ctx, page_id: str):
    try:
        return page_format.find(ctx, page_id)
    except lib.UsageError as exc:
        raise lib.Refused(str(exc)) from exc


def cmd_archive(ctx, argv: list[str]) -> int:
    if len(argv) != 1:
        raise lib.UsageError("handbook archive: exactly one ID is required")
    page = _find_page(ctx, argv[0])
    if page.status != "active":
        raise lib.Refused(f"handbook archive: {page.id} is not active")
    page_format.set_status(ctx, page.id, "archived")
    pages, _problems = page_format.pages(ctx)
    routes_view.write(ctx, pages)
    index_view.write(ctx, pages)
    print(f"handbook: archived {page.id}")
    return 0


def cmd_restore(ctx, argv: list[str]) -> int:
    if len(argv) != 1:
        raise lib.UsageError("handbook restore: exactly one ID is required")
    page = _find_page(ctx, argv[0])
    if page.status != "archived":
        raise lib.Refused(f"handbook restore: {page.id} is not archived")
    page_format.set_status(ctx, page.id, "active")
    pages, _problems = page_format.pages(ctx)
    routes_view.write(ctx, pages)
    index_view.write(ctx, pages)
    print(f"handbook: restored {page.id}")
    return 0


def cmd_check(ctx, argv: list[str]) -> int:
    if argv:
        raise lib.UsageError("handbook check: takes no arguments")
    problems = _problems(ctx)
    for problem in problems:
        print(problem)
    print(f"handbook check: {len(problems)} problem(s)")
    return 1 if problems else 0


HANDLERS = {
    ("list",): cmd_list,
    ("routes",): cmd_routes,
    ("check",): cmd_check,
    ("index",): cmd_index,
    ("new",): cmd_new,
    ("archive",): cmd_archive,
    ("restore",): cmd_restore,
}


def extra_commands(ctx) -> list[dict]:
    return lib.protocol_commands(ctx.root / "tools" / "handbook" / "protocol.toml", HANDLERS)
