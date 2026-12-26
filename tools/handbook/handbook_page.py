"""Handbook page packages: ID directories, frontmatter, H1 and user files."""

from __future__ import annotations

import re
import sys
sys.dont_write_bytecode = True
import tomllib
from dataclasses import dataclass
from pathlib import Path

import lib

PAGE_NAME = "page.md"
KEY_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
ID_RE = re.compile(r"^HBK\d{8}T\d{6}Z[0-9A-Z]{4}$")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")


def handbook_dir(ctx) -> Path:
    return ctx.root / ".agents" / "handbook"


def entries_dir(ctx) -> Path:
    return handbook_dir(ctx) / "entries"


def _protocol(ctx) -> tuple[set[str], set[str]]:
    """Read the page contract from the workspace root at call time."""
    with (ctx.root / "tools" / "handbook" / "protocol.toml").open("rb") as handle:
        data = tomllib.load(handle)
    fields = [field for field in data.get("fields", []) if isinstance(field, dict)]
    statuses = {
        str(value)
        for field in fields
        if field.get("name") == "status"
        for value in field.get("values", [])
    }
    names = {str(field.get("name")) for field in fields}
    return statuses, names


@dataclass(frozen=True)
class Page:
    path: Path
    id: str
    fields: dict
    body: str

    @property
    def status(self) -> str:
        return str(self.fields.get("status") or "")

    @property
    def key(self) -> str | None:
        value = self.fields.get("key")
        return str(value) if value else None

    @property
    def when(self) -> str | None:
        value = self.fields.get("when")
        return str(value) if value else None

    @property
    def title(self) -> str:
        h1 = [line[2:].strip() for line in self.body.splitlines() if line.startswith("# ")]
        return h1[0] if h1 else ""


def page_dirs(ctx) -> list[Path]:
    entries = entries_dir(ctx)
    if not entries.is_dir():
        return []
    return sorted(path for path in entries.iterdir() if path.is_dir())


def _parse(ctx, path: Path) -> tuple[dict, str, list[str]]:
    problems: list[str] = []
    try:
        fields, body = lib.parse_markdown(ctx.host.fs.read_text(path))
    except lib.UsageError as exc:
        return {}, "", [f"{path.parent.name}/{path.name}: {exc}"]
    return fields, body, problems


def _page_problems(
    path: Path, fields: dict, body: str, statuses: set[str], field_names: set[str]
) -> list[str]:
    where = path.parent.name
    problems: list[str] = []
    if not ID_RE.fullmatch(where):
        problems.append(f"{where}: PAGE-1 page directory must be HBK<timestamp><suffix>")
    unknown = sorted(set(fields) - field_names)
    if unknown:
        problems.append(f"{where}: PAGE-2 unknown frontmatter fields {unknown}")
    if fields.get("status") not in statuses:
        problems.append(f"{where}: PAGE-3 status must be active or archived")
    key = fields.get("key")
    when = fields.get("when")
    if key is not None and not KEY_RE.fullmatch(str(key)):
        problems.append(f"{where}: PAGE-4 key must be lowercase-hyphenated")
    if bool(key) != bool(when):
        problems.append(f"{where}: PAGE-5 key and when must be present together")
    if when is not None and (not str(when).strip() or "\n" in str(when)):
        problems.append(f"{where}: PAGE-6 when must be one non-empty line")
    h1 = [line for line in body.splitlines() if line.startswith("# ")]
    if len(h1) != 1:
        problems.append(f"{where}: PAGE-7 page.md needs exactly one H1")
    for item in path.parent.rglob("*"):
        if item.is_symlink():
            problems.append(f"{where}: PAGE-8 symlinks are not allowed: {item.name}")
    return problems


def _link_problems(ctx, page: Page, handbook: Path) -> list[str]:
    problems: list[str] = []
    for markdown in page.path.rglob("*.md"):
        for line in ctx.host.fs.read_text(markdown).splitlines():
            for target in LINK_RE.findall(line):
                target = target.strip()
                if target.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                raw = target.split("#", 1)[0]
                if not raw:
                    continue
                destination = (markdown.parent / raw).resolve()
                try:
                    destination.relative_to(handbook.resolve())
                except ValueError:
                    problems.append(f"{page.id}: LINK-1 link escapes handbook: {target}")
                    continue
                if not destination.exists():
                    problems.append(f"{page.id}: LINK-2 link target is missing: {target}")
    return problems


def pages(ctx) -> tuple[list[Page], list[str]]:
    found: list[Page] = []
    problems: list[str] = []
    statuses, field_names = _protocol(ctx)
    handbook = handbook_dir(ctx)
    for directory in page_dirs(ctx):
        path = directory / PAGE_NAME
        if not ctx.host.fs.exists(path):
            problems.append(f"{directory.name}: PAGE-0 page.md is missing")
            continue
        fields, body, parse_problems = _parse(ctx, path)
        problems.extend(parse_problems)
        if parse_problems:
            continue
        page = Page(path=directory, id=directory.name, fields=fields, body=body)
        problems.extend(_page_problems(path, fields, body, statuses, field_names))
        problems.extend(_link_problems(ctx, page, handbook))
        found.append(page)
    keys: dict[str, str] = {}
    for page in found:
        if not page.key:
            continue
        if page.key in keys:
            problems.append(f"{page.id}: KEY-1 duplicate key {page.key!r} also used by {keys[page.key]}")
        else:
            keys[page.key] = page.id
    return found, problems


def find(ctx, page_id: str) -> Page:
    for page in pages(ctx)[0]:
        if page.id == page_id:
            return page
    raise lib.UsageError(f"handbook: no page {page_id!r}")


def render(status: str, key: str | None, when: str | None, title: str, body: str = "") -> str:
    fields: dict = {"status": status}
    if key:
        fields["key"] = key
    if when:
        fields["when"] = when
    text = body.strip()
    if not text:
        text = f"# {title}\n"
    return lib.render_markdown(fields, text)


def ensure_entries(ctx) -> None:
    ctx.host.fs.mkdir(entries_dir(ctx))


def create(ctx, title: str, key: str | None = None, when: str | None = None) -> Page:
    title = title.strip()
    if not title:
        raise lib.UsageError("handbook new: --title is empty")
    if bool(key) != bool(when):
        raise lib.UsageError("handbook new: --key and --when must be present together")
    if key is not None:
        if not KEY_RE.fullmatch(key):
            raise lib.Refused("handbook new: key must be lowercase-hyphenated")
        if any(page.key == key for page in pages(ctx)[0]):
            raise lib.Refused(f"handbook new: key {key!r} is already registered")
    ensure_entries(ctx)
    entries = entries_dir(ctx)
    page_id = ctx.new_id("HBK", int(ctx.config["ids"]["prefix_length"]), entries)
    directory = entries / page_id
    directory.mkdir()
    text = render("active", key, when, title)
    ctx.host.fs.write_text_atomic(directory / PAGE_NAME, text)
    return find(ctx, page_id)


def set_status(ctx, page_id: str, status: str) -> Page:
    statuses, _field_names = _protocol(ctx)
    if status not in statuses:
        raise lib.UsageError(f"handbook: unknown status {status!r}")
    page = find(ctx, page_id)
    text = ctx.host.fs.read_text(page.path.joinpath(PAGE_NAME))
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        raise lib.UsageError(f"handbook: {page.id}/page.md has no frontmatter")
    try:
        end = next(index for index in range(1, len(lines)) if lines[index].strip() == "---")
    except StopIteration as exc:
        raise lib.UsageError(f"handbook: {page.id}/page.md frontmatter is not closed") from exc
    changed = 0
    for index in range(1, end):
        key, separator, _value = lines[index].partition(":")
        if separator and key.strip() == "status":
            ending = "\n" if lines[index].endswith("\n") else ""
            lines[index] = f"status: {status}{ending}"
            changed += 1
    if changed != 1:
        raise lib.UsageError(
            f"handbook: {page.id}/page.md must contain exactly one status field"
        )
    # Archive/restore own only the status value: field order, body whitespace and user
    # files stay byte-for-byte as the owner wrote them.
    ctx.host.fs.write_text_atomic(page.path / PAGE_NAME, "".join(lines))
    return find(ctx, page_id)
