"""Pure shared helpers for the workspace tools; host-specific code lives in tools/host/.

This module owns no workspace root, host or mutable process state. Root-bound helpers
take the explicit ``ctx.host``; session-registry storage uses the root carried by that
host. The kernel writes the registry, the check tool owns its contract, and tools read
it for session references.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import secrets
import sys
sys.dont_write_bytecode = True
import tomllib
from datetime import datetime, timezone
from pathlib import Path

ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
CJK = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")
VERSION_TAG_RE = re.compile(
    r"^v(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-(?P<prerelease>[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?$"
)
STAMP_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$")
ID_SUFFIX_RE = re.compile(r"^[A-Z0-9]{3}\d{8}T\d{6}Z([0-9A-Z]{4})$")
SUFFIX_BASE = len(ALPHABET)
SUFFIX_MAX = SUFFIX_BASE**4 - 1
SUFFIX_WINDOW = 4096

# Imported code is immutable for a test process; workspace data is always read fresh.
# Keying by source content lets identical tool code serve many temporary roots while an
# edited executable still reloads. No config, manifest or record is cached here.
_CODE_CACHE: dict[tuple[str, str], object] = {}


def load_code_module(module_name: str, path: Path) -> object:
    """Load Python code by content, independent of the workspace root it came from."""
    resolved = Path(path).resolve()
    digest = hashlib.sha256(resolved.read_bytes()).hexdigest()
    key = (module_name, digest)
    cached = _CODE_CACHE.get(key)
    if cached is not None:
        sys.modules[module_name] = cached
        return cached
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise UsageError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    _CODE_CACHE[key] = module
    return module


class WorkspaceError(Exception):
    exit_code = 2


class CheckFailed(WorkspaceError):
    exit_code = 1


class UsageError(WorkspaceError):
    exit_code = 2


class Refused(WorkspaceError):
    exit_code = 3


def root_command(config: dict) -> str:
    try:
        return config["repo"]["command"]
    except KeyError as exc:  # pragma: no cover - configuration is validated upstream
        raise UsageError("config.toml: [repo].command is required") from exc


def read_version_tag(path: Path) -> str:
    """Read the one local version record: root ``VERSION``, an annotated SemVer tag.

    The tag keeps its leading ``v``; user-facing version surfaces use the same spelling.
    ``update`` uses the same reader so version display, spec, and release comparison cannot
    drift from the file or from one another.
    """
    source = Path(path)
    try:
        text = source.read_text(encoding="utf-8").strip()
    except FileNotFoundError as exc:
        raise UsageError("VERSION is missing at the workspace root") from exc
    except (OSError, UnicodeError) as exc:
        raise UsageError(f"VERSION cannot be read: {exc}") from exc
    if not text or "\n" in text or "\r" in text:
        raise UsageError("VERSION must contain one vMAJOR.MINOR.PATCH[-prerelease] tag")
    match = VERSION_TAG_RE.fullmatch(text)
    if match is None:
        raise UsageError(f"version {text!r} is not a vMAJOR.MINOR.PATCH[-prerelease] tag")
    prerelease = match.group("prerelease")
    if prerelease and any(
        part.isdigit() and len(part) > 1 and part.startswith("0")
        for part in prerelease.split(".")
    ):
        raise UsageError(f"version {text!r} has a leading zero in a prerelease identifier")
    return text


def root_version(path: Path) -> str:
    """Return the user-facing version for ``--version`` and ``spec.version``: the root tag."""
    return read_version_tag(path)


def canonical_tool_order(metadata: dict[str, tuple[int | None, bool]]) -> list[str]:
    """Foundation tools by base_order, then other required tools by name, then optional tools by name."""
    base = sorted(
        (base_order, name)
        for name, (base_order, optional) in metadata.items()
        if base_order is not None and not optional
    )
    required = sorted(
        name for name, (base_order, optional) in metadata.items() if base_order is None and not optional
    )
    optional = sorted(name for name, (base_order, optional) in metadata.items() if optional)
    return [name for _, name in base] + required + optional


def prefix_registry(config: dict) -> dict[str, str]:
    raw = config.get("ids", {}).get("prefixes", {})
    registry: dict[str, str] = {}
    for key, value in raw.items():
        if isinstance(value, dict):
            registry.update(value)
        else:
            registry[key] = value
    return registry


def protocol_commands(manifest_path: Path, handlers: dict[tuple[str, ...], object]) -> list[dict]:
    """Build dynamic command declarations from one single-protocol manifest."""
    with manifest_path.open("rb") as handle:
        data = tomllib.load(handle)
    commands: list[dict] = []
    for raw in data.get("commands", []):
        for field in ("startup_order", "finish_order"):
            if field in raw:
                raise UsageError(
                    f"{manifest_path}: {field} is only allowed on tool.toml commands"
                )
        verb = raw.get("name")
        if not verb:
            raise UsageError(f"{manifest_path}: protocol command needs a name")
        path = (str(verb),)
        handler = handlers.get(path)
        if handler is None:
            raise UsageError(f"{manifest_path}: no handler for protocol command {' '.join(path)}")
        commands.append(
            {
                "path": path,
                "summary": raw.get("summary", ""),
                "params": raw.get("params", []),
                "mutates": bool(raw.get("mutates", False)),
                "requires_session": bool(raw.get("requires_session", False)),
                "handler": handler,
            }
        )
    return commands


SESSION_LOCK_TIMEOUT = 5.0
SESSION_ROWS = (
    "# Sessions",
    "Append-only, in first_seen order: one row per session on its first session-required command.",
    "",
    "| session | first_seen |",
    "|---|---|",
)
SESSION_ROW_RE = re.compile(r"^\| `([^`]+)` \| (\S+) \|$")


def _sessions_file(host_obj) -> Path:
    return host_obj.fs.root / ".agents" / "sessions.md"


def _session_lock_file(host_obj) -> Path:
    return host_obj.fs.root / "tmp" / "cache" / "kernel" / "sessions.lock"


def read_session_rows(host_obj) -> list[tuple[str, str]]:
    sessions = _sessions_file(host_obj)
    if not host_obj.fs.exists(sessions):
        return []
    rows: list[tuple[str, str]] = []
    for line in host_obj.fs.read_text(sessions).splitlines():
        match = SESSION_ROW_RE.match(line.strip())
        if match:
            rows.append((match.group(1), match.group(2)))
    return rows


def read_session_ledger(host_obj) -> dict[str, str]:
    return dict(read_session_rows(host_obj))


def session_ledger_problems(host_obj) -> list[str]:
    sessions = _sessions_file(host_obj)
    if not host_obj.fs.exists(sessions):
        return ["sessions.md: the ledger is missing"]
    problems: list[str] = []
    text = host_obj.fs.read_text(sessions)
    if not is_english(text):
        problems.append("sessions.md: LANG-1 the ledger is not English")
    previous: datetime | None = None
    seen: set[str] = set()
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line.startswith("|"):
            continue
        if line in ("| session | first_seen |", "|---|---|"):
            continue
        match = SESSION_ROW_RE.match(line)
        if not match:
            problems.append(f"sessions.md:{number}: LEDGER-1 malformed session row")
            continue
        session, first_seen = match.group(1), match.group(2)
        if session in seen:
            problems.append(f"sessions.md:{number}: LEDGER-2 duplicate session {session}")
        seen.add(session)
        try:
            stamp = parse_stamp(first_seen)
        except UsageError:
            problems.append(
                f"sessions.md:{number}: LEDGER-3 first_seen {first_seen!r} is not an RFC 3339 timestamp"
            )
            continue
        if previous is not None and stamp < previous:
            problems.append(f"sessions.md:{number}: LEDGER-4 rows are not ordered by first_seen")
        previous = stamp
    return problems


def _session_row(session: str, first_seen: str) -> str:
    return f"| `{session}` | {first_seen} |"


def _append_session(host_obj, session: str) -> None:
    rows = read_session_rows(host_obj)
    if any(existing == session for existing, _ in rows):
        return
    sessions = _sessions_file(host_obj)
    if host_obj.fs.exists(sessions):
        text = host_obj.fs.read_text(sessions)
    else:
        text = "\n".join(SESSION_ROWS) + "\n"
    if text and not text.endswith("\n"):
        text += "\n"
    now = host_obj.clock.now_local()
    if rows:
        try:
            previous = parse_stamp(rows[-1][1])
            current = parse_stamp(now)
        except UsageError as exc:
            raise WorkspaceError(f"sessions.md: {exc}") from exc
        if current < previous:
            raise WorkspaceError(
                "sessions.md: first_seen would move backwards from "
                f"{rows[-1][1]} to {now}; check the host clock"
            )
    host_obj.fs.write_text_atomic(sessions, text + _session_row(session, now) + "\n")


def ensure_session(host_obj, session: str) -> None:
    if not session:
        return
    with host_obj.lock.exclusive(_session_lock_file(host_obj), timeout=SESSION_LOCK_TIMEOUT):
        _append_session(host_obj, session)


def now_stamp() -> str:
    """The plain wall-clock timestamp form used by standalone helpers and tests.

    Workspace commands use ``ctx.now_stamp()`` so their host clock stays explicit.
    """
    return datetime.now().astimezone().isoformat(timespec="seconds")


def now_utc() -> datetime:
    """The plain UTC clock used by standalone ID helpers and tests."""
    return datetime.now(timezone.utc)


def parse_markdown(text: str) -> tuple[dict, str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise UsageError("record: frontmatter must start with ---")
    try:
        end = lines.index("---", 1)
    except ValueError as exc:
        raise UsageError("record: frontmatter has no closing ---") from exc
    fields: dict = {}
    index = 1
    while index < end:
        line = lines[index]
        if not line.strip():
            index += 1
            continue
        key, sep, value = line.partition(":")
        if not sep:
            raise UsageError(f"record: frontmatter line is not a field: {line!r}")
        key = key.strip()
        if key in fields:
            raise UsageError(f"record: duplicate frontmatter field {key!r}")
        value = value.strip()
        if value in ("|", "|-", "|+", ">", ">-", ">+"):
            marker = value
            key_indent = len(line) - len(line.lstrip())
            block: list[str] = []
            index += 1
            while index < end:
                candidate = lines[index]
                if candidate.strip() and len(candidate) - len(candidate.lstrip()) <= key_indent:
                    break
                block.append(candidate)
                index += 1
            content = [part for part in block if part.strip()]
            if not content:
                value = ""
            else:
                indent = min(len(part) - len(part.lstrip()) for part in content)
                stripped = [part[indent:] if part.strip() else "" for part in block]
                if marker.startswith(">"):
                    value = " ".join(part.strip() for part in stripped if part.strip())
                else:
                    value = "\n".join(stripped).rstrip("\n")
                if not marker.endswith("-"):
                    value += "\n"
            fields[key] = value
            continue
        if value in ("", "null", "~"):
            fields[key] = None
        elif len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
            fields[key] = value[1:-1]
        else:
            fields[key] = value
        index += 1
    body = "\n".join(lines[end + 1 :]).lstrip("\n")
    return fields, body


def render_markdown(fields: dict, body: str) -> str:
    lines = ["---"]
    for key, value in fields.items():
        if value is None:
            lines.append(f"{key}: null")
        else:
            lines.append(f"{key}: {value}")
    lines.append("---")
    lines.append("")
    lines.append(body.rstrip() + "\n")
    return "\n".join(lines)


def first_h1(body: str) -> str | None:
    for line in body.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return None


def sections(body: str) -> dict[str, str]:
    found: dict[str, list[str]] = {}
    current: str | None = None
    for line in body.splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            found[current] = []
        elif current is not None:
            found[current].append(line)
    return {key: "\n".join(lines).strip() for key, lines in found.items()}


def append_to_section(body: str, title: str, line: str) -> str:
    marker = f"## {title}"
    lines = body.splitlines()
    try:
        start = lines.index(marker)
    except ValueError as exc:
        raise UsageError(f"record: section {title!r} is missing") from exc
    end = len(lines)
    for index in range(start + 1, len(lines)):
        if lines[index].startswith("## "):
            end = index
            break
    insert_at = end
    while insert_at > start + 1 and not lines[insert_at - 1].strip():
        insert_at -= 1
    lines.insert(insert_at, line)
    return "\n".join(lines)


def ids_in(entries: Path) -> set[str]:
    if not entries.exists():
        return set()
    found: set[str] = set()
    for path in entries.iterdir():
        if path.name.startswith("."):
            continue
        found.add(path.name if path.is_dir() else path.stem)
    return found


def id_timestamp(value: str) -> str | None:
    match = re.match(r"^[A-Z0-9]{3}(\d{8}T\d{6}Z)", value)
    return match.group(1) if match else None


def parse_stamp(value: str | None) -> datetime:
    """Parse one RFC 3339 timestamp; a date without an offset is not a timestamp."""
    text = str(value or "").strip()
    if not STAMP_RE.match(text):
        raise UsageError(f"time: {value!r} is not an RFC 3339 timestamp with seconds and an offset")
    normalized = text[:-1] + "+00:00" if text.endswith("Z") else text
    try:
        when = datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise UsageError(f"time: {value!r} is not a valid RFC 3339 timestamp") from exc
    return when


def view_stamp(value: str | None) -> str:
    """Render a stored timestamp for a generated view: local offset, seconds."""
    try:
        when = parse_stamp(value)
    except UsageError:
        return "?"
    return when.astimezone().isoformat(timespec="seconds")


def view_id_stamp(value: str | None) -> str:
    """Render the UTC timestamp embedded in a record ID for a generated view."""
    stamp = id_timestamp(str(value or ""))
    if stamp is None:
        return "?"
    try:
        when = datetime.strptime(stamp, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return "?"
    return when.astimezone().isoformat(timespec="seconds")


def stamp_sort_key(value: str | None) -> tuple[int, datetime | str]:
    """Return a total-order key for a stored instant; invalid values sort last."""
    try:
        return (0, parse_stamp(value))
    except UsageError:
        return (1, str(value or ""))


def date_of(value: str | None) -> str | None:
    """Return the local date of a stored timestamp, or None when it is not one."""
    try:
        return parse_stamp(value).astimezone().date().isoformat()
    except UsageError:
        return None


def count_lines(pairs: list[tuple[str, int]]) -> list[str]:
    """Render generated count pairs as one Markdown line each."""
    return [f"- {label}: {count}" for label, count in pairs]


class TableMarkup(str):
    """Preformatted inline Markdown for a generated-table cell."""


def table_markup(value: str) -> TableMarkup:
    """Mark a pre-escaped inline Markdown cell (for example a link) for table_row."""
    return TableMarkup(value)


def table_cell(value: object) -> str:
    """Render one generated-table cell: one line, pipe-safe, no truncation.

    Plain text escapes backslashes before pipes, so a raw backslash next to a
    pipe stays literal instead of becoming an unescaped table delimiter.
    Preformatted Markdown cells carry their own inline escapes via table_markup.
    """
    text = " ".join(str(value).split())
    if isinstance(value, TableMarkup):
        return text.replace("|", "\\|")
    return text.replace("\\", "\\\\").replace("|", "\\|")


def table_row(*cells: object) -> str:
    """Render one generated Markdown table row from its cells."""
    return "| " + " | ".join(table_cell(cell) for cell in cells) + " |"


def id_suffix(value: str) -> str | None:
    match = ID_SUFFIX_RE.match(value)
    return match.group(1) if match else None


def suffix_value(suffix: str) -> int:
    """Decode a fixed four-character Crockford suffix to its integer order."""
    if len(suffix) != 4:
        raise UsageError(f"id: suffix {suffix!r} must be exactly four characters")
    value = 0
    for char in suffix:
        try:
            digit = ALPHABET.index(char)
        except ValueError as exc:
            raise UsageError(f"id: suffix {suffix!r} is not Crockford base32") from exc
        value = value * SUFFIX_BASE + digit
    return value


def suffix_text(value: int) -> str:
    """Encode an integer as a fixed four-character Crockford suffix."""
    if not 0 <= value <= SUFFIX_MAX:
        raise UsageError(f"id: suffix value {value} is out of range")
    digits: list[str] = []
    for _ in range(4):
        digits.append(ALPHABET[value % SUFFIX_BASE])
        value //= SUFFIX_BASE
    return "".join(reversed(digits))


class IdAllocator:
    """Allocate IDs for one directory in one process, reserving candidates before their files exist."""

    def __init__(self, entries: Path):
        self.entries = entries
        self.reserved: set[str] = set()

    def next(self, prefix: str, length: int) -> str:
        return new_id(prefix, length, self.entries, reserved=self.reserved)


def new_id(
    prefix: str,
    length: int,
    entries: Path,
    reserved: set[str] | None = None,
    *,
    now: datetime | None = None,
    randbelow=None,
) -> str:
    if len(prefix) != length:
        raise UsageError(f"id: prefix {prefix!r} is not {length} characters")
    existing = ids_in(entries)
    pending = set(reserved or ())
    stamps = [stamp for value in existing | pending if (stamp := id_timestamp(value))]
    stamp = (now or now_utc()).strftime("%Y%m%dT%H%M%SZ")
    if stamps and stamp < max(stamps):
        stamp = max(stamps)
    used = [
        suffix_value(suffix)
        for value in existing | pending
        if id_timestamp(value) == stamp and (suffix := id_suffix(value)) is not None
    ]
    high = max(used, default=-1)
    low = high + 1
    if low > SUFFIX_MAX:
        raise WorkspaceError("id: the four-character suffix space is exhausted for this second; retry in the next second")
    cap = min(low + SUFFIX_WINDOW - 1, SUFFIX_MAX)
    value = low + (randbelow or secrets.randbelow)(cap - low + 1)
    candidate = f"{prefix}{stamp}{suffix_text(value)}"
    if candidate in existing or candidate in pending:
        raise WorkspaceError("id: allocated a duplicate candidate; retry")
    if reserved is not None:
        reserved.add(candidate)
    return candidate


def is_english(text: str) -> bool:
    return CJK.search(text) is None


def emit(value: object) -> None:
    json.dump(value, sys.stdout, ensure_ascii=False, indent=2, sort_keys=False)
    sys.stdout.write("\n")
