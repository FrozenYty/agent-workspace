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
sys.dont_write_bytecode = True
from dataclasses import dataclass
from functools import total_ordering
from pathlib import Path

import lib

ROOT = lib.ROOT
VERSION_FILE = ROOT / "VERSION"
CACHE_ROOT = ROOT / "tmp" / "cache" / "update"
MERGE_GUIDE = "docs/how-to/apply-template-update.md"
GIT_TIMEOUT = 120

SEMVER_RE = re.compile(
    r"^v(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-(?P<prerelease>[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?$"
)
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
    if not ctx.host.fs.exists(VERSION_FILE):
        raise lib.UsageError("VERSION is missing at the workspace root")
    text = ctx.host.fs.read_text(VERSION_FILE).strip()
    if not text or "\n" in text or "\r" in text:
        raise lib.UsageError("VERSION must contain one vMAJOR.MINOR.PATCH[-prerelease] tag")
    return _parse_version(text)


def _source(ctx) -> str:
    table = ctx.config.get("tools", {}).get("update", {})
    source = table.get("source") if isinstance(table, dict) else None
    if not isinstance(source, str) or not source.strip():
        raise lib.UsageError("config [tools.update].source is required")
    return source.strip()


def _git(args: list[str], *, cwd: Path | None = None) -> str:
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
            timeout=GIT_TIMEOUT,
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


def _rmtree(path: Path) -> None:
    def _retry(function, target, error_info) -> None:
        os.chmod(target, stat.S_IWRITE | stat.S_IREAD)
        function(target)

    shutil.rmtree(path, onerror=_retry)


def _remote_tags(source: str) -> dict[str, str]:
    """Return tag -> peeled commit for annotated SemVer tags only."""
    output = _git(["ls-remote", "--tags", source])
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


def _inspect(ctx) -> tuple[Version, str, dict[str, str], Version, str, list[Version]]:
    local = _local_version(ctx)
    source = _source(ctx)
    tags = _remote_tags(source)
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
    local, source, _, latest, state, releases = _inspect(ctx)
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
        print("Run `python tools/tools.py update download` to fetch from/to snapshots into tmp.")
    return 0


def _clone_snapshot(source: str, tag: str, commit: str, destination: Path) -> None:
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
        ]
    )
    head = _git(["-C", str(destination), "rev-parse", "HEAD"]).strip()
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
        f"created_at = {_toml_string(lib.now_stamp())}",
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
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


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
    local, source, tags, latest, state, releases = _inspect(ctx)
    if state == "up to date":
        print(f"update: local version {local.tag} is up to date; nothing to download")
        return 0
    if state == "local version is ahead":
        print(f"update: local version {local.tag} is ahead of the latest release; nothing to download")
        return 0
    old_commit = tags[local.tag]
    new_commit = tags[latest.tag]
    CACHE_ROOT.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f".{latest.tag}.", dir=CACHE_ROOT))
    target = CACHE_ROOT / latest.tag
    try:
        _clone_snapshot(source, local.tag, old_commit, staging / "from")
        _clone_snapshot(source, latest.tag, new_commit, staging / "to")
        changed = _changed_files(staging / "from", staging / "to")
        _write_update_toml(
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
    print(f"Downloaded template snapshots {local.tag} -> {latest.tag}")
    print(f"Bundle: {target.relative_to(ROOT).as_posix()}/")
    print(f"Read {target.relative_to(ROOT).as_posix()}/update.toml and follow {MERGE_GUIDE}.")
    print("Nothing tracked was changed.")
    return 0


def check(ctx) -> list[str]:
    problems: list[str] = []
    try:
        _local_version(ctx)
    except lib.WorkspaceError as exc:
        problems.append(f"update: VERSION: {exc}")
    try:
        _source(ctx)
    except lib.WorkspaceError as exc:
        problems.append(f"update: {exc}")
    return problems


HANDLERS = {
    ("status",): cmd_status,
    ("download",): cmd_download,
}
