"""Identity lease schema and entries."""

from __future__ import annotations

import sys
sys.dont_write_bytecode = True
import tomllib
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import lib

from identity_common import FILL, ID_RE, LEASE_RE, LEASES, LEASE_SCHEMA, SESSION_RE, SUC_RE


@dataclass(frozen=True)
class LeaseField:
    name: str
    type: str
    required: bool
    summary: str


LEASE_TYPES = ("lease-id", "timestamp", "identity", "session", "succession", "text")


def load_schema() -> list[LeaseField]:
    with LEASE_SCHEMA.open("rb") as handle:
        data = tomllib.load(handle)
    if data.get("schema") != 1:
        raise lib.UsageError("identity/lease.toml: schema must be 1")
    raw_fields = data.get("fields")
    if not isinstance(raw_fields, list) or not raw_fields:
        raise lib.UsageError("identity/lease.toml: fields must be a non-empty list")
    fields: list[LeaseField] = []
    names: set[str] = set()
    for entry in raw_fields:
        name = entry.get("name")
        field_type = entry.get("type")
        if not name or name in names:
            raise lib.UsageError("identity/lease.toml: field names must be non-empty and unique")
        if field_type not in LEASE_TYPES:
            raise lib.UsageError(f"identity/lease.toml: field {name} has an unknown type")
        if not entry.get("summary"):
            raise lib.UsageError(f"identity/lease.toml: field {name} needs a summary")
        names.add(name)
        fields.append(
            LeaseField(
                name=name,
                type=field_type,
                required=bool(entry.get("required", True)),
                summary=entry["summary"],
            )
        )
    return fields


def scan_entries() -> tuple[list[dict], list[str]]:
    fs = lib.host().fs
    if not fs.exists(LEASES):
        return [], []
    result: list[dict] = []
    problems: list[str] = []
    for path in sorted(fs.list_dir(LEASES)):
        if path.suffix != ".md":
            continue
        if not LEASE_RE.match(path.stem):
            problems.append(f"{path.name}: PLACE-1 lease entries must use an LSE ID as the filename")
            continue
        try:
            fields, body = lib.parse_markdown(fs.read_text(path))
            result.append({"path": path, "name": path.stem, "fm": fields, "body": body, "h1": lib.first_h1(body)})
        except lib.WorkspaceError as exc:
            problems.append(f"{path.name}: PARSE-1 {exc}")
    return result, problems


def entries() -> list[dict]:
    result, _ = scan_entries()
    return result


def load(value: str) -> dict:
    for entry in entries():
        if entry["name"] == value:
            return entry
    raise lib.UsageError(f"identity: no lease {value!r}")


def lease_type(fm: dict) -> str:
    has_from = bool(fm.get("from"))
    has_to = bool(fm.get("to"))
    if not has_from and has_to:
        return "assume"
    if has_from and not has_to:
        return "release"
    if has_from and has_to:
        return "takeover"
    return "invalid"


def latest_by_identity(items: list[dict]) -> dict[str, dict]:
    latest: dict[str, dict] = {}
    for entry in items:
        identity = entry["fm"].get("identity")
        if not identity:
            continue
        current = latest.get(identity)
        key = (entry["fm"].get("at", ""), entry["name"])
        if current is None or key > (current["fm"].get("at", ""), current["name"]):
            latest[identity] = entry
    return latest


def active(items: list[dict]) -> dict[str, dict]:
    return {identity: entry for identity, entry in latest_by_identity(items).items() if entry["fm"].get("to")}


def session_bound(session: str, items: list[dict]) -> bool:
    return any(entry["fm"].get("to") == session for entry in active(items).values())


def latest(identity: str) -> dict | None:
    return latest_by_identity(entries()).get(identity)


def create(identity: str, from_session: str | None, to_session: str | None, succession: str | None, reason: str | None) -> str:
    value = lib.new_id("LSE", int(lib.load_config()["ids"]["prefix_length"]), LEASES)
    lib.host().fs.mkdir(LEASES)
    values = {
        "id": value,
        "at": lib.host().clock.now_local(precise=True),
        "identity": identity,
        "from": from_session,
        "to": to_session,
        "succession": succession,
        "reason": reason,
    }
    fields: dict[str, object] = {}
    for field in load_schema():
        if field.name not in values:
            raise lib.UsageError(f"identity/lease.toml: field {field.name!r} has no writer")
        fields[field.name] = values[field.name]
    body = f"# Lease — {identity}\n"
    lib.host().fs.write_text_atomic(LEASES / f"{value}.md", lib.render_markdown(fields, body))
    return value


def problems(entry: dict, cards: dict[str, dict], sessions: dict[str, str]) -> list[str]:
    where = entry["path"].name
    fm = entry["fm"]
    result: list[str] = []
    fields = load_schema()
    expected = [field.name for field in fields]
    if set(fm) != set(expected):
        result.append(f"{where}: SHAPE-1 lease fields are not exact")
        return result
    for field in fields:
        value = fm.get(field.name)
        if value is None:
            if field.required:
                result.append(f"{where}: SHAPE-1 {field.name} is required")
            continue
        if field.type == "lease-id":
            if not LEASE_RE.match(str(value)):
                result.append(f"{where}: ID-1 id is not an LSE ID")
            if value != entry["name"]:
                result.append(f"{where}: ID-1 id must equal filename")
        elif field.type == "timestamp":
            try:
                at = datetime.fromisoformat(str(value))
                if at.tzinfo is None:
                    result.append(f"{where}: SHAPE-1 at must carry an offset")
                elif at > lib.host().clock.now_utc():
                    result.append(f"{where}: SHAPE-1 at is in the future")
            except ValueError:
                result.append(f"{where}: SHAPE-1 at must be a local ISO timestamp")
        elif field.type == "identity":
            if not ID_RE.match(str(value)):
                result.append(f"{where}: SHAPE-1 identity is not an identity ID")
            elif value not in cards:
                result.append(f"{where}: REF-1 identity does not exist")
        elif field.type == "session":
            if not SESSION_RE.match(str(value)):
                result.append(f"{where}: SHAPE-1 {field.name} is not a session")
            elif value not in sessions:
                result.append(f"{where}: REF-1 session {value} is not in the workspace ledger")
        elif field.type == "succession":
            if not SUC_RE.match(str(value)):
                result.append(f"{where}: SHAPE-1 succession is not a SUC ID")
        elif field.type == "text":
            if not str(value).strip():
                result.append(f"{where}: SHAPE-1 {field.name} is empty")
    if not LEASE_RE.match(entry["name"]):
        result.append(f"{where}: ID-1 filename is not an LSE ID")
    kind = lease_type(fm)
    if kind == "assume":
        if fm.get("reason") is not None:
            result.append(f"{where}: SHAPE-2 assume has a reason")
    elif kind == "release":
        if not fm.get("succession"):
            result.append(f"{where}: SHAPE-2 release needs a succession")
        if fm.get("reason") is not None:
            result.append(f"{where}: SHAPE-2 release has a reason")
    elif kind == "takeover":
        if not str(fm.get("reason") or "").strip():
            result.append(f"{where}: SHAPE-2 takeover needs a reason")
        if fm.get("from") == fm.get("to"):
            result.append(f"{where}: SHAPE-2 takeover needs two sessions")
    else:
        result.append(f"{where}: SHAPE-2 lease must have exactly one endpoint or two distinct endpoints")
    expected_h1 = f"Lease — {fm.get('identity', '')}"
    if entry["h1"] != expected_h1:
        result.append(f"{where}: SHAPE-2 H1 must read {expected_h1!r}")
    if "## " in entry["body"] or "\n|" in entry["body"]:
        result.append(f"{where}: SHAPE-2 lease body must be the H1 only")
    if FILL in entry["body"]:
        result.append(f"{where}: SHAPE-2 lease body has a fill placeholder")
    if not lib.is_english(entry["body"]):
        result.append(f"{where}: LANG-1 lease is not English")
    return result


def relations(items: list[dict]) -> list[str]:
    result: list[str] = []
    latest_items = latest_by_identity(items)
    sessions: dict[str, str] = {}
    for identity, entry in latest_items.items():
        session = entry["fm"].get("to")
        if not session:
            continue
        if session in sessions:
            result.append(f"leases/{entry['name']}: SHAPE-3 session {session} holds {sessions[session]} and {identity}")
        sessions[session] = identity
    return result
