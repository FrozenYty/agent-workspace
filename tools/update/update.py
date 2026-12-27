"""update — template release status and snapshot downloads."""

from __future__ import annotations

import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
sys.dont_write_bytecode = True
from dataclasses import dataclass
from datetime import timedelta
from functools import total_ordering
from pathlib import Path
import tomllib

import lib

MERGE_GUIDE = "docs/how-to/apply-template-update.md"
DEFAULT_GIT_TIMEOUT_SECONDS = 120
DEFAULT_NOTICE = True
DEFAULT_NOTICE_TTL_HOURS = 24
DEFAULT_NOTICE_TIMEOUT_SECONDS = 10
DEFAULT_MAX_RETRIES = 1
MAX_RETRIES_LIMIT = 10
DEFAULT_TOTAL_TIMEOUT_SECONDS = 360
RETRY_PAUSE_SECONDS = 1.0
NOTICE_SCHEMA = 2

# One tag contract for display/spec validation and release selection.
SEMVER_RE = lib.VERSION_TAG_RE
PEELED = "^{}"


@total_ordering
@dataclass(frozen=True)
class Version:
    tag: str
    major: int
    minor: int
    patch: int
    prerelease: tuple[str, ...] | None

    def sort_key(self) -> tuple:
        base = (self.major, self.minor, self.patch)
        if self.prerelease is None:
            return base + (1, ())
        identifiers = tuple(
            (0, int(part)) if part.isdigit() else (1, part) for part in self.prerelease
        )
        return base + (0, identifiers)

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, Version):
            return NotImplemented
        return self.sort_key() < other.sort_key()


def _parse_version(value: str) -> Version:
    raw = str(value or "").strip()
    match = SEMVER_RE.fullmatch(raw)
    if match is None:
        raise lib.UsageError(
            f"version {raw!r} is not a vMAJOR.MINOR.PATCH[-prerelease] tag"
        )
    prerelease = match.group("prerelease")
    identifiers: tuple[str, ...] | None = None
    if prerelease is not None:
        identifiers = tuple(prerelease.split("."))
        if any(part.isdigit() and len(part) > 1 and part.startswith("0") for part in identifiers):
            raise lib.UsageError(f"version {raw!r} has a leading zero in a prerelease identifier")
    return Version(
        tag=raw,
        major=int(match.group(1)),
        minor=int(match.group(2)),
        patch=int(match.group(3)),
        prerelease=identifiers,
    )


def _local_version(ctx) -> Version:
    return _parse_version(lib.read_version_tag(ctx.root / "VERSION"))


def _update_table(ctx) -> dict:
    tools = ctx.config.get("tools", {})
    table = tools.get("update", {}) if isinstance(tools, dict) else {}
    return table if isinstance(table, dict) else {}


def _source(ctx) -> str:
    source = _update_table(ctx).get("source")
    if not isinstance(source, str) or not source.strip():
        raise lib.UsageError("config [tools.update].source is required")
    return source.strip()


def _config_bool(ctx, key: str, default: bool) -> bool:
    value = _update_table(ctx).get(key, default)
    if not isinstance(value, bool):
        raise lib.UsageError(f"config [tools.update].{key} must be true or false")
    return value


def _config_positive_int(ctx, key: str, default: int) -> int:
    value = _update_table(ctx).get(key, default)
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise lib.UsageError(f"config [tools.update].{key} must be a positive integer")
    return value


def _config_retry_count(ctx, key: str, default: int) -> int:
    value = _update_table(ctx).get(key, default)
    if isinstance(value, bool) or not isinstance(value, int) or not (0 <= value <= MAX_RETRIES_LIMIT):
        raise lib.UsageError(
            f"config [tools.update].{key} must be an integer from 0 to {MAX_RETRIES_LIMIT}"
        )
    return value


def _git_timeout(ctx) -> int:
    return _config_positive_int(ctx, "git_timeout_seconds", DEFAULT_GIT_TIMEOUT_SECONDS)


def _retry_count(ctx) -> int:
    return _config_retry_count(ctx, "max_retries", DEFAULT_MAX_RETRIES)


def _total_timeout(ctx) -> int:
    return _config_positive_int(ctx, "total_timeout_seconds", DEFAULT_TOTAL_TIMEOUT_SECONDS)


def _cache_root(ctx) -> Path:
    return ctx.root / "tmp" / "cache" / "update"


def _notice_path(ctx) -> Path:
    return _cache_root(ctx) / "notice.toml"


def _git(
    args: list[str],
    *,
    cwd: Path | None = None,
    timeout: int = DEFAULT_GIT_TIMEOUT_SECONDS,
) -> str:
    env = dict(os.environ)
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GIT_OPTIONAL_LOCKS"] = "0"
    try:
        completed = subprocess.run(
            ["git", *args],
            cwd=str(cwd) if cwd is not None else None,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except FileNotFoundError as exc:
        raise lib.UsageError("git is not available") from exc
    except subprocess.TimeoutExpired as exc:
        raise lib.UsageError(f"git {args[0]} timed out") from exc
    if completed.returncode != 0:
        lines = (completed.stderr or completed.stdout or "").strip().splitlines()
        detail = lines[-1] if lines else f"exit {completed.returncode}"
        raise lib.UsageError(f"git {args[0]} failed: {detail}")
    return completed.stdout


def _now_monotonic() -> float:
    return time.monotonic()


def _pause(seconds: float) -> None:
    time.sleep(seconds)


class _NetworkBudget:
    """One wall-clock budget shared by all network work in an update invocation."""

    def __init__(self, total_seconds: int):
        self.total_seconds = total_seconds
        self._deadline = _now_monotonic() + total_seconds

    def remaining(self) -> float:
        return max(0.0, self._deadline - _now_monotonic())

    def pause_before_retry(self) -> bool:
        if self.remaining() <= RETRY_PAUSE_SECONDS:
            return False
        _pause(RETRY_PAUSE_SECONDS)
        return self.remaining() > 0


def _deadline_exceeded(total_seconds: int) -> lib.UsageError:
    return lib.UsageError(f"network operation timed out after {total_seconds}s")


def _with_network_retry(
    operation,
    *,
    budget: _NetworkBudget,
    per_attempt_timeout: int,
    max_retries: int,
):
    """Run one network operation, retrying any git failure within the shared budget.

    The per-attempt timeout is the operation's normal timeout. A retry uses the remaining
    invocation budget, capped by that timeout. Timeouts are eligible failures; a full
    timeout consumes the budget when the remaining allowance is the limiting bound.
    """
    last_error: lib.UsageError | None = None
    for attempt in range(max_retries + 1):
        remaining = budget.remaining()
        if remaining <= 0:
            break
        attempt_timeout = min(float(per_attempt_timeout), remaining)
        try:
            return operation(attempt_timeout)
        except lib.UsageError as exc:
            if "git is not available" in str(exc):
                raise
            last_error = exc
            if attempt >= max_retries:
                raise
            if not budget.pause_before_retry():
                break
    if last_error is not None and budget.remaining() > 0:
        raise last_error
    raise _deadline_exceeded(budget.total_seconds)


def _rmtree(path: Path) -> None:
    def _retry(function, target, error_info) -> None:
        os.chmod(target, stat.S_IWRITE | stat.S_IREAD)
        function(target)

    shutil.rmtree(path, onerror=_retry)


def _remote_tags(
    source: str,
    *,
    timeout: int = DEFAULT_GIT_TIMEOUT_SECONDS,
    max_retries: int = 0,
    budget: _NetworkBudget | None = None,
) -> dict[str, str]:
    """Return tag -> peeled commit for annotated SemVer tags only."""
    if budget is None:
        budget = _NetworkBudget(DEFAULT_TOTAL_TIMEOUT_SECONDS)

    def fetch(attempt_timeout: float) -> str:
        return _git(["ls-remote", "--tags", source], timeout=attempt_timeout)

    output = _with_network_retry(
        fetch,
        budget=budget,
        per_attempt_timeout=timeout,
        max_retries=max_retries,
    )
    direct: dict[str, str] = {}
    peeled: dict[str, str] = {}
    for line in output.splitlines():
        parts = line.split(None, 1)
        if len(parts) != 2 or not parts[1].startswith("refs/tags/"):
            continue
        sha, ref = parts[0], parts[1][len("refs/tags/") :]
        if ref.endswith(PEELED):
            peeled[ref[: -len(PEELED)]] = sha
        else:
            direct[ref] = sha
    return {
        tag: peeled[tag]
        for tag in direct
        if tag in peeled and SEMVER_RE.fullmatch(tag)
    }


def _latest(tags: dict[str, str]) -> Version:
    if not tags:
        raise lib.UsageError("source has no annotated SemVer release tags")
    return max((_parse_version(tag) for tag in tags), key=lambda version: version.sort_key())


def _compare_url(source: str, old: str, new: str) -> str | None:
    match = re.fullmatch(r"https?://github\.com/([^/]+)/([^/]+?)(?:\.git)?/?", source.strip())
    if match is None:
        return None
    return f"https://github.com/{match.group(1)}/{match.group(2)}/compare/{old}...{new}"


def _field(label: str, value: str) -> None:
    print(f"{label:<15}{value}")


def _inspect(
    ctx,
    *,
    timeout: int | None = None,
    max_retries: int | None = None,
    budget: _NetworkBudget | None = None,
) -> tuple[Version, str, dict[str, str], Version, str, list[Version]]:
    if timeout is None:
        timeout = _git_timeout(ctx)
    if max_retries is None:
        max_retries = _retry_count(ctx)
    if budget is None:
        budget = _NetworkBudget(_total_timeout(ctx))
    local = _local_version(ctx)
    source = _source(ctx)
    tags = _remote_tags(
        source,
        timeout=timeout,
        max_retries=max_retries,
        budget=budget,
    )
    latest = _latest(tags)
    if local.tag not in tags:
        if local > latest:
            return local, source, tags, latest, "local version is ahead", []
        raise lib.UsageError(f"local version {local.tag} is not an annotated release tag at source")
    if local < latest:
        state = "update available"
        releases = sorted(
            (
                _parse_version(tag)
                for tag in tags
                if local < _parse_version(tag) <= latest
            ),
            key=lambda version: version.sort_key(),
        )
    elif local == latest:
        state = "up to date"
        releases = []
    else:
        state = "local version is ahead"
        releases = []
    return local, source, tags, latest, state, releases


def cmd_status(ctx, argv: list[str]) -> int:
    if argv:
        raise lib.UsageError("update status: takes no arguments")
    timeout = _git_timeout(ctx)
    max_retries = _retry_count(ctx)
    budget = _NetworkBudget(_total_timeout(ctx))
    local, source, _, latest, state, releases = _inspect(
        ctx,
        timeout=timeout,
        max_retries=max_retries,
        budget=budget,
    )
    latest_text = latest.tag + (" (prerelease)" if latest.prerelease else "")
    _field("source", source)
    _field("local version", local.tag)
    _field("latest version", latest_text)
    _field("status", state)
    if releases:
        _field("releases", ", ".join(version.tag for version in releases))
        url = _compare_url(source, local.tag, latest.tag)
        if url:
            _field("compare", url)
    if state == "update available":
        print()
        print("run `python tools/tools.py update download` to fetch from/to snapshots into tmp")
    return 0


def _cache_age(ctx, created_at: str) -> timedelta | None:
    try:
        when = lib.parse_stamp(created_at)
    except lib.WorkspaceError:
        return None
    age = ctx.now_utc() - when
    if age < timedelta(0):
        return None
    return age


def _read_notice(ctx, source: str) -> dict | None:
    path = _notice_path(ctx)
    try:
        if not ctx.host.fs.exists(path):
            return None
        data = tomllib.loads(ctx.host.fs.read_text(path))
    except (OSError, tomllib.TOMLDecodeError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    if data.get("schema") != NOTICE_SCHEMA or data.get("source") != source:
        return None
    created_at = data.get("created_at")
    if not isinstance(created_at, str):
        return None
    if not isinstance(data.get("from_version"), str) or not isinstance(data.get("to_version"), str):
        return None
    try:
        old = _parse_version(data["from_version"])
        new = _parse_version(data["to_version"])
    except lib.WorkspaceError:
        return None
    raw_releases = data.get("releases")
    if not isinstance(raw_releases, list) or not all(isinstance(tag, str) for tag in raw_releases):
        return None
    try:
        releases = [_parse_version(tag) for tag in raw_releases]
    except lib.WorkspaceError:
        return None
    if releases != sorted(releases, key=lambda version: version.sort_key()):
        return None
    if len(set(v.tag for v in releases)) != len(releases):
        return None
    if old < new:
        if not releases or releases[-1] != new:
            return None
        if any(not (old < version <= new) for version in releases):
            return None
    elif releases:
        return None
    return {
        "created_at": created_at,
        "from": old,
        "to": new,
        "releases": releases,
    }


def _fresh(age: timedelta | None, ttl_hours: int) -> bool:
    if age is None:
        return False
    return age < timedelta(hours=ttl_hours)


def _write_notice(
    ctx,
    *,
    source: str,
    old: Version,
    new: Version,
    releases: list[Version],
) -> None:
    lines = [
        f"schema = {NOTICE_SCHEMA}",
        f"source = {_toml_string(source)}",
        f"created_at = {_toml_string(ctx.now_stamp())}",
        "",
        f"from_version = {_toml_string(old.tag)}",
        f"to_version = {_toml_string(new.tag)}",
        f"releases = [{', '.join(_toml_string(version.tag) for version in releases)}]",
    ]
    try:
        ctx.host.fs.write_text_atomic(_notice_path(ctx), "\n".join(lines) + "\n")
    except OSError:
        # The notice cache is disposable; a failed write must not hide a detected notice.
        pass


def _print_notice(old: Version, new: Version) -> None:
    suffix = " (prerelease)" if new.prerelease else ""
    print(
        f"update: local version {old.tag} -> {new.tag}{suffix}; "
        "run `python tools/tools.py update status`"
    )


def _notice_failure_reason(exc: lib.WorkspaceError) -> str:
    message = str(exc).lower()
    if "timed out" in message:
        return "network timeout"
    if "config " in message:
        return "configuration error"
    if "version" in message:
        return "local version error"
    if "source" in message:
        return "source error"
    if "git" in message:
        return "network error"
    return "source error"


def _print_notice_failure(exc: lib.WorkspaceError) -> int:
    reason = _notice_failure_reason(exc)
    print(
        f"update: check failed ({reason}); will retry on next invocation; "
        "run `python tools/tools.py update status` for details",
        file=sys.stderr,
    )
    return 2


def cmd_notice(ctx, argv: list[str]) -> int:
    if argv:
        raise lib.UsageError("update notice: takes no arguments")
    try:
        enabled = _config_bool(ctx, "notice", DEFAULT_NOTICE)
    except lib.WorkspaceError as exc:
        return _print_notice_failure(exc)
    if not enabled:
        return 0
    try:
        ttl_hours = _config_positive_int(ctx, "notice_ttl_hours", DEFAULT_NOTICE_TTL_HOURS)
        timeout = _config_positive_int(
            ctx, "notice_timeout_seconds", DEFAULT_NOTICE_TIMEOUT_SECONDS
        )
        max_retries = _retry_count(ctx)
        total_timeout = _total_timeout(ctx)
        local = _local_version(ctx)
        source = _source(ctx)
    except lib.WorkspaceError as exc:
        return _print_notice_failure(exc)
    cached = _read_notice(ctx, source)
    if cached is not None:
        fresh = _fresh(_cache_age(ctx, cached["created_at"]), ttl_hours)
        old, new = cached["from"], cached["to"]
        if local == old:
            if old < new:
                _print_notice(old, new)
                return 0
            if fresh:
                return 0
            # The cached relation is up to date/ahead and stale: refresh for a newer release.
        elif local >= new and fresh:
            return 0
        # Otherwise local changed to an intermediate/older version, or the cache is stale.
    try:
        budget = _NetworkBudget(total_timeout)
        local, source, _, latest, state, releases = _inspect(
            ctx,
            timeout=timeout,
            max_retries=max_retries,
            budget=budget,
        )
    except lib.WorkspaceError as exc:
        return _print_notice_failure(exc)
    _write_notice(ctx, source=source, old=local, new=latest, releases=releases)
    if state == "update available":
        _print_notice(local, latest)
    return 0


def _clone_snapshot(
    source: str,
    tag: str,
    commit: str,
    destination: Path,
    *,
    timeout: int = DEFAULT_GIT_TIMEOUT_SECONDS,
    max_retries: int = 0,
    budget: _NetworkBudget | None = None,
) -> None:
    if budget is None:
        budget = _NetworkBudget(DEFAULT_TOTAL_TIMEOUT_SECONDS)

    def clone(attempt_timeout: float) -> None:
        if destination.exists():
            _rmtree(destination)
        _git(
            [
                "-c",
                "core.autocrlf=false",
                "-c",
                "advice.detachedHead=false",
                "clone",
                "--quiet",
                "--depth",
                "1",
                "--branch",
                tag,
                "--single-branch",
                "--template=",
                source,
                str(destination),
            ],
            timeout=attempt_timeout,
        )

    _with_network_retry(
        clone,
        budget=budget,
        per_attempt_timeout=timeout,
        max_retries=max_retries,
    )
    head = _git(["-C", str(destination), "rev-parse", "HEAD"], timeout=timeout).strip()
    if head != commit:
        raise lib.UsageError(f"cloned {tag} is {head}, expected {commit}")
    if not (destination / "VERSION").is_file():
        raise lib.UsageError(f"snapshot {tag} has no VERSION file")
    snapshot_version = (destination / "VERSION").read_text(encoding="utf-8").strip()
    if snapshot_version != tag:
        raise lib.UsageError(f"snapshot {tag} contains VERSION {snapshot_version!r}")
    _rmtree(destination / ".git")


def _tree_files(root: Path) -> dict[str, bytes]:
    found: dict[str, bytes] = {}
    for path in sorted(root.rglob("*")):
        if path.is_file() or path.is_symlink():
            found[path.relative_to(root).as_posix()] = path.read_bytes()
    return found


def _changed_files(old: Path, new: Path) -> list[dict[str, str]]:
    before = _tree_files(old)
    after = _tree_files(new)
    changed: list[dict[str, str]] = []
    for path in sorted(set(before) | set(after)):
        if path not in before:
            status = "added"
        elif path not in after:
            status = "deleted"
        elif before[path] != after[path]:
            status = "modified"
        else:
            continue
        changed.append({"path": path, "status": status})
    return changed


def _toml_string(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def _write_update_toml(
    ctx,
    path: Path,
    *,
    source: str,
    old: Version,
    old_commit: str,
    new: Version,
    new_commit: str,
    releases: list[str],
    compare_url: str | None,
    changed: list[dict[str, str]],
) -> None:
    lines = [
        "schema = 1",
        f"source = {_toml_string(source)}",
        f"created_at = {_toml_string(ctx.now_stamp())}",
        "",
        f"from_version = {_toml_string(old.tag)}",
        f"from_commit = {_toml_string(old_commit)}",
        f"to_version = {_toml_string(new.tag)}",
        f"to_commit = {_toml_string(new_commit)}",
        "",
        f"releases = [{', '.join(_toml_string(tag) for tag in releases)}]",
    ]
    if compare_url:
        lines.append(f"compare_url = {_toml_string(compare_url)}")
    lines.extend(
        [
            f"merge_guide = {_toml_string(MERGE_GUIDE)}",
            "",
            "changed_files = [",
        ]
    )
    for item in changed:
        lines.append(
            f"  {{ path = {_toml_string(item['path'])}, status = {_toml_string(item['status'])} }},"
        )
    lines.append("]")
    ctx.host.fs.write_text_atomic(path, "\n".join(lines) + "\n")


def _replace_target(staging: Path, target: Path) -> None:
    previous: Path | None = None
    if target.exists():
        previous = target.with_name(f".{target.name}.previous-{os.getpid()}")
        if previous.exists():
            _rmtree(previous)
        os.replace(target, previous)
    try:
        os.replace(staging, target)
    except Exception:
        if previous is not None and previous.exists() and not target.exists():
            os.replace(previous, target)
        raise
    if previous is not None:
        if previous.exists():
            _rmtree(previous)


def cmd_download(ctx, argv: list[str]) -> int:
    if argv:
        raise lib.UsageError("update download: takes no arguments")
    timeout = _git_timeout(ctx)
    max_retries = _retry_count(ctx)
    budget = _NetworkBudget(_total_timeout(ctx))
    local, source, tags, latest, state, releases = _inspect(
        ctx,
        timeout=timeout,
        max_retries=max_retries,
        budget=budget,
    )
    if state == "up to date":
        print(f"update: local version {local.tag} is up to date; nothing to download")
        return 0
    if state == "local version is ahead":
        print(f"update: local version {local.tag} is ahead of the latest release; nothing to download")
        return 0
    old_commit = tags[local.tag]
    new_commit = tags[latest.tag]
    cache_root = _cache_root(ctx)
    ctx.host.fs.mkdir(cache_root)
    staging = Path(tempfile.mkdtemp(prefix=f".{latest.tag}.", dir=cache_root))
    target = cache_root / latest.tag
    try:
        _clone_snapshot(
            source,
            local.tag,
            old_commit,
            staging / "from",
            timeout=timeout,
            max_retries=max_retries,
            budget=budget,
        )
        _clone_snapshot(
            source,
            latest.tag,
            new_commit,
            staging / "to",
            timeout=timeout,
            max_retries=max_retries,
            budget=budget,
        )
        changed = _changed_files(staging / "from", staging / "to")
        _write_update_toml(
            ctx,
            staging / "update.toml",
            source=source,
            old=local,
            old_commit=old_commit,
            new=latest,
            new_commit=new_commit,
            releases=[version.tag for version in releases],
            compare_url=_compare_url(source, local.tag, latest.tag),
            changed=changed,
        )
        _replace_target(staging, target)
    finally:
        if staging.exists():
            _rmtree(staging)
    print(f"update: downloaded template snapshots {local.tag} -> {latest.tag}")
    print(f"bundle: {target.relative_to(ctx.root).as_posix()}/")
    print(f"read: {target.relative_to(ctx.root).as_posix()}/update.toml; follow {MERGE_GUIDE}")
    print("nothing tracked was changed")
    return 0


def check(ctx) -> list[str]:
    problems: list[str] = []
    try:
        _local_version(ctx)
    except lib.WorkspaceError as exc:
        problems.append(f"update: {exc}")
    try:
        _source(ctx)
    except lib.WorkspaceError as exc:
        problems.append(f"update: {exc}")
    for key, default, kind in (
        ("notice", DEFAULT_NOTICE, "bool"),
        ("notice_ttl_hours", DEFAULT_NOTICE_TTL_HOURS, "int"),
        ("notice_timeout_seconds", DEFAULT_NOTICE_TIMEOUT_SECONDS, "int"),
        ("git_timeout_seconds", DEFAULT_GIT_TIMEOUT_SECONDS, "int"),
        ("max_retries", DEFAULT_MAX_RETRIES, "retries"),
        ("total_timeout_seconds", DEFAULT_TOTAL_TIMEOUT_SECONDS, "int"),
    ):
        try:
            if kind == "bool":
                _config_bool(ctx, key, default)
            elif kind == "retries":
                _config_retry_count(ctx, key, default)
            else:
                _config_positive_int(ctx, key, default)
        except lib.WorkspaceError as exc:
            problems.append(f"update: {exc}")
    return problems


HANDLERS = {
    ("status",): cmd_status,
    ("download",): cmd_download,
    ("notice",): cmd_notice,
}
