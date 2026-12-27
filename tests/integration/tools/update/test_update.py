from __future__ import annotations

import importlib.util
import re
import shutil
import subprocess
import sys
import tomllib
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.support import ROOT, run_ws

REMOTE = "https://github.com/FrozenYty/agent-workspace"


@pytest.fixture(autouse=True)
def _baseline_local_version(workspace):
    """Update tests use their own local release, independent of the template VERSION."""
    _set_version(workspace, "v0.1.0")


def _git(cwd: Path, *args: str) -> str:
    completed = subprocess.run(
        ["git", "-C", str(cwd), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    assert completed.returncode == 0, completed.stderr
    return completed.stdout.strip()


def _make_upstream(
    tmp_path: Path,
    releases: list[tuple[str, dict[str, str | None]]],
    *,
    lightweight: tuple[str, ...] = (),
    name: str = "template",
) -> Path:
    repo = tmp_path / f"{name}-source"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "config", "user.name", "Update Test")
    _git(repo, "config", "user.email", "update-test@example.com")
    for version, files in releases:
        (repo / "VERSION").write_text(version + "\n", encoding="utf-8", newline="\n")
        for relative, content in files.items():
            path = repo / relative
            if content is None:
                if path.exists():
                    path.unlink()
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8", newline="\n")
        _git(repo, "add", "-A")
        _git(repo, "commit", "-q", "-m", f"release {version}")
        _git(repo, "tag", "-a", version, "-m", f"release {version}")
    for tag in lightweight:
        _git(repo, "tag", tag)
    bare = tmp_path / f"{name}-upstream.git"
    _git(tmp_path, "clone", "-q", "--bare", str(repo), str(bare))
    return bare


def _set_source(workspace: Path, source: Path) -> None:
    config = workspace / "config.toml"
    text = config.read_text(encoding="utf-8")
    pattern = re.compile(r'(?m)^source = ".*"$')
    assert pattern.search(text)
    config.write_text(
        pattern.sub(f'source = "{source.as_uri()}"', text, count=1),
        encoding="utf-8",
        newline="\n",
    )


def _set_version(workspace: Path, value: str) -> None:
    (workspace / "VERSION").write_text(value + "\n", encoding="utf-8", newline="\n")


def _set_update_field(workspace: Path, key: str, literal: str) -> None:
    config = workspace / "config.toml"
    text = config.read_text(encoding="utf-8")
    pattern = re.compile(rf"(?m)^{re.escape(key)} = .*$")
    assert pattern.search(text), key
    config.write_text(
        pattern.sub(f"{key} = {literal}", text, count=1),
        encoding="utf-8",
        newline="\n",
    )


def _notice_path(workspace: Path) -> Path:
    return workspace / "tmp" / "cache" / "update" / "notice.toml"


def _notice_cache(workspace: Path) -> dict:
    return tomllib.loads(_notice_path(workspace).read_text(encoding="utf-8"))


def _set_notice_created_at(workspace: Path, when: datetime) -> None:
    path = _notice_path(workspace)
    text = path.read_text(encoding="utf-8")
    stamp = when.astimezone().isoformat(timespec="seconds")
    updated, count = re.subn(
        r'(?m)^created_at = ".*"$',
        f'created_at = "{stamp}"',
        text,
        count=1,
    )
    assert count == 1
    path.write_text(updated, encoding="utf-8", newline="\n")


def _ago(**kwargs) -> datetime:
    return datetime.now(timezone.utc) - timedelta(**kwargs)


def _digest(root: Path) -> dict[str, bytes]:
    result: dict[str, bytes] = {}
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.relative_to(root).parts[0] != "tmp":
            result[path.relative_to(root).as_posix()] = path.read_bytes()
    return result


def _source(tmp_path: Path) -> Path:
    return _make_upstream(
        tmp_path,
        [
            ("v0.1.0", {"tools/example.txt": "one\n", "docs/old.md": "old\n"}),
            ("v0.2.0-rc.1", {"tools/example.txt": "rc\n"}),
            (
                "v0.2.0",
                {"tools/example.txt": "two\n", "docs/new.md": "new\n", "docs/old.md": None},
            ),
        ],
    )


def test_status_reports_update_with_prereleases_and_is_read_only(workspace, tmp_path):
    _set_source(workspace, _source(tmp_path))
    before = _digest(workspace)
    result = run_ws(workspace, "update", "status", session=None)
    assert result.ok, result.stderr
    assert "local version  v0.1.0" in result.stdout
    assert "latest version v0.2.0" in result.stdout
    assert "status         update available" in result.stdout
    assert "v0.2.0-rc.1" in result.stdout
    assert not (workspace / "tmp" / "cache" / "update").exists()
    assert _digest(workspace) == before


def test_status_includes_a_prerelease_as_latest(workspace, tmp_path):
    source = _make_upstream(
        tmp_path,
        [("v0.1.0", {"a.txt": "a\n"}), ("v0.2.0-rc.1", {"a.txt": "rc\n"})],
    )
    _set_source(workspace, source)
    result = run_ws(workspace, "update", "status", session=None)
    assert result.ok, result.stderr
    assert "latest version v0.2.0-rc.1 (prerelease)" in result.stdout
    assert "status         update available" in result.stdout


def test_semver_precedence_orders_prereleases_and_ignores_lightweight_tags(workspace, tmp_path):
    source = _make_upstream(
        tmp_path,
        [
            ("v0.1.0", {"a.txt": "a\n"}),
            ("v0.2.0-beta.2", {"a.txt": "b2\n"}),
            ("v0.2.0-beta.11", {"a.txt": "b11\n"}),
        ],
        lightweight=("v0.9.0",),
    )
    _set_source(workspace, source)
    result = run_ws(workspace, "update", "status", session=None)
    assert result.ok, result.stderr
    assert "latest version v0.2.0-beta.11 (prerelease)" in result.stdout
    assert "v0.2.0-beta.2" in result.stdout


def test_stable_release_is_latest_over_its_prerelease(workspace, tmp_path):
    source = _make_upstream(
        tmp_path,
        [
            ("v0.1.0", {"a.txt": "a\n"}),
            ("v0.2.0-rc.1", {"a.txt": "rc\n"}),
            ("v0.2.0", {"a.txt": "stable\n"}),
        ],
    )
    _set_source(workspace, source)
    result = run_ws(workspace, "update", "status", session=None)
    assert result.ok, result.stderr
    assert "latest version v0.2.0" in result.stdout
    assert "(prerelease)" not in result.stdout


def test_up_to_date_ahead_and_missing_base(workspace, tmp_path):
    source = _make_upstream(
        tmp_path,
        [("v0.1.0", {"a.txt": "a\n"}), ("v0.2.0", {"a.txt": "b\n"})],
    )
    _set_source(workspace, source)
    _set_version(workspace, "v0.2.0")
    result = run_ws(workspace, "update", "status", session=None)
    assert result.ok, result.stderr
    assert "status         up to date" in result.stdout

    _set_version(workspace, "v0.3.0")
    result = run_ws(workspace, "update", "status", session=None)
    assert result.ok, result.stderr
    assert "status         local version is ahead" in result.stdout

    _set_version(workspace, "v0.1.5")
    result = run_ws(workspace, "update", "status", session=None)
    assert result.returncode == 2
    assert "not an annotated release tag" in result.stderr


def test_download_creates_per_target_layout_and_manifest(workspace, tmp_path):
    _set_source(workspace, _source(tmp_path))
    before = _digest(workspace)
    result = run_ws(workspace, "update", "download", session=None)
    assert result.ok, result.stderr
    assert _digest(workspace) == before
    target = workspace / "tmp" / "cache" / "update" / "v0.2.0"
    assert target.is_dir()
    assert not (target / "from" / ".git").exists()
    assert not (target / "to" / ".git").exists()
    assert (target / "from" / "VERSION").read_text(encoding="utf-8").strip() == "v0.1.0"
    assert (target / "to" / "VERSION").read_text(encoding="utf-8").strip() == "v0.2.0"
    assert (target / "from" / "tools" / "example.txt").read_text(encoding="utf-8") == "one\n"
    assert (target / "to" / "tools" / "example.txt").read_text(encoding="utf-8") == "two\n"
    data = tomllib.loads((target / "update.toml").read_text(encoding="utf-8"))
    assert data["schema"] == 1
    assert data["from_version"] == "v0.1.0"
    assert data["to_version"] == "v0.2.0"
    assert data["releases"] == ["v0.2.0-rc.1", "v0.2.0"]
    assert data["merge_guide"] == "docs/how-to/apply-template-update.md"
    changed = {item["path"]: item["status"] for item in data["changed_files"]}
    assert changed["VERSION"] == "modified"
    assert changed["tools/example.txt"] == "modified"
    assert changed["docs/old.md"] == "deleted"
    assert changed["docs/new.md"] == "added"
    assert "compare_url" not in data
    assert "v0.2.0-rc.1" in data["releases"]


def test_download_replaces_only_the_target_directory(workspace, tmp_path):
    _set_source(workspace, _source(tmp_path))
    first = run_ws(workspace, "update", "download", session=None)
    assert first.ok, first.stderr
    target = workspace / "tmp" / "cache" / "update" / "v0.2.0"
    (target / "stale.txt").write_text("stale\n", encoding="utf-8")
    other = workspace / "tmp" / "cache" / "update" / "v9.9.9"
    other.mkdir(parents=True)
    (other / "keep.txt").write_text("keep\n", encoding="utf-8")

    second = run_ws(workspace, "update", "download", session=None)
    assert second.ok, second.stderr
    assert not (target / "stale.txt").exists()
    assert (other / "keep.txt").read_text(encoding="utf-8") == "keep\n"
    assert tomllib.loads((target / "update.toml").read_text(encoding="utf-8"))["to_version"] == "v0.2.0"


def test_failed_download_preserves_existing_target_cache(workspace, tmp_path):
    _set_source(workspace, _source(tmp_path))
    first = run_ws(workspace, "update", "download", session=None)
    assert first.ok, first.stderr
    target = workspace / "tmp" / "cache" / "update" / "v0.2.0"
    manifest = (target / "update.toml").read_bytes()
    (target / "marker.txt").write_text("keep\n", encoding="utf-8")
    missing = tmp_path / "missing-upstream.git"
    _set_source(workspace, missing)
    failed = run_ws(workspace, "update", "download", session=None)
    assert failed.returncode == 2
    assert (target / "update.toml").read_bytes() == manifest
    assert (target / "marker.txt").read_text(encoding="utf-8") == "keep\n"


def test_download_is_noop_when_up_to_date_or_ahead(workspace, tmp_path):
    source = _make_upstream(
        tmp_path,
        [("v0.1.0", {"a.txt": "a\n"}), ("v0.2.0", {"a.txt": "b\n"})],
    )
    _set_source(workspace, source)
    _set_version(workspace, "v0.2.0")
    result = run_ws(workspace, "update", "download", session=None)
    assert result.ok, result.stderr
    assert "up to date" in result.stdout
    assert not (workspace / "tmp" / "cache" / "update").exists()

    _set_version(workspace, "v0.3.0")
    result = run_ws(workspace, "update", "download", session=None)
    assert result.ok, result.stderr
    assert "ahead" in result.stdout
    assert not (workspace / "tmp" / "cache" / "update").exists()


def test_status_does_not_touch_existing_cache(workspace, tmp_path):
    _set_source(workspace, _source(tmp_path))
    download = run_ws(workspace, "update", "download", session=None)
    assert download.ok, download.stderr
    target = workspace / "tmp" / "cache" / "update" / "v0.2.0"
    before = {
        path.relative_to(target).as_posix(): (path.read_bytes(), path.stat().st_mtime_ns)
        for path in target.rglob("*")
        if path.is_file()
    }
    status = run_ws(workspace, "update", "status", session=None)
    assert status.ok, status.stderr
    after = {
        path.relative_to(target).as_posix(): (path.read_bytes(), path.stat().st_mtime_ns)
        for path in target.rglob("*")
        if path.is_file()
    }
    assert after == before


def test_download_prerelease_target(workspace, tmp_path):
    source = _make_upstream(
        tmp_path,
        [("v0.1.0", {"a.txt": "a\n"}), ("v0.2.0-rc.1", {"a.txt": "rc\n"})],
    )
    _set_source(workspace, source)
    result = run_ws(workspace, "update", "download", session=None)
    assert result.ok, result.stderr
    target = workspace / "tmp" / "cache" / "update" / "v0.2.0-rc.1"
    assert target.is_dir()
    assert (target / "to" / "VERSION").read_text(encoding="utf-8").strip() == "v0.2.0-rc.1"
    data = tomllib.loads((target / "update.toml").read_text(encoding="utf-8"))
    assert data["to_version"] == "v0.2.0-rc.1"


def test_local_check_is_offline_and_validates_version_and_source(workspace, tmp_path):
    _set_source(workspace, tmp_path / "does-not-exist.git")
    before = _digest(workspace)
    checked = run_ws(workspace, "check", session=None)
    assert checked.ok, checked.stdout + checked.stderr
    assert _digest(workspace) == before

    _set_version(workspace, "v0.1")
    checked = run_ws(workspace, "check", session=None)
    assert checked.returncode == 1
    assert "update: version 'v0.1' is not a vMAJOR.MINOR.PATCH[-prerelease] tag" in checked.stdout

    _set_version(workspace, "v0.1.0")
    config = workspace / "config.toml"
    text = config.read_text(encoding="utf-8")
    stripped = re.sub(r"(?ms)^\[tools\.update\]\n.*?(?=^\[|\Z)", "", text)
    assert stripped != text
    config.write_text(stripped, encoding="utf-8", newline="\n")
    checked = run_ws(workspace, "check", session=None)
    assert checked.returncode == 1
    assert "[tools.update].source is required" in checked.stdout


def test_update_cache_can_be_cleaned_with_tmp(workspace, tmp_path):
    _set_source(workspace, _source(tmp_path))
    assert run_ws(workspace, "update", "download", session=None).ok
    assert (workspace / "tmp" / "cache" / "update" / "v0.2.0").is_dir()
    cleaned = run_ws(workspace, "tmp", "cache", "clean", "update", session=None)
    assert cleaned.ok, cleaned.stderr
    assert not (workspace / "tmp" / "cache" / "update").exists()


def test_github_source_produces_a_compare_url():
    sys.path.insert(0, str(ROOT / "tools"))
    spec = importlib.util.spec_from_file_location("ws_update_unit", ROOT / "tools" / "update" / "update.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["ws_update_unit"] = module
    spec.loader.exec_module(module)
    assert module._compare_url(REMOTE, "v0.1.0", "v0.2.0-rc.1") == (
        "https://github.com/FrozenYty/agent-workspace/compare/v0.1.0...v0.2.0-rc.1"
    )
    assert module._compare_url("file:///tmp/template", "v0.1.0", "v0.2.0") is None


UPDATE_BANNER = "run `python tools/tools.py update status`"
NOTICE_FAILURE_TAIL = "will retry on next invocation; run `python tools/tools.py update status` for details"


def _notice_failure(reason: str) -> str:
    return f"update: check failed ({reason}); {NOTICE_FAILURE_TAIL}\n"


def test_notice_prints_update_from_cache_and_writes_only_notice(workspace, tmp_path):
    source = _source(tmp_path)
    _set_source(workspace, source)
    before = _digest(workspace)

    first = run_ws(workspace, "update", "notice", session=None)

    assert first.ok, first.stderr
    assert first.stderr == ""
    assert first.stdout == f"update: local version v0.1.0 -> v0.2.0; {UPDATE_BANNER}\n"
    cache = _notice_cache(workspace)
    assert cache["schema"] == 2
    assert "result" not in cache
    assert cache["source"] == source.as_uri()
    assert cache["from_version"] == "v0.1.0"
    assert cache["to_version"] == "v0.2.0"
    assert cache["releases"] == ["v0.2.0-rc.1", "v0.2.0"]
    assert datetime.fromisoformat(cache["created_at"]).tzinfo is not None
    assert _digest(workspace) == before
    target = workspace / "tmp" / "cache" / "update"
    assert sorted(path.name for path in target.iterdir()) == ["notice.toml"]

    # Removing the source proves the second call is answered from the fresh cache.
    cached_before = _notice_path(workspace).read_bytes()
    shutil.move(str(source), str(tmp_path / "offline-source.git"))
    second = run_ws(workspace, "update", "notice", session=None)
    assert second.ok and second.stderr == ""
    assert second.stdout == first.stdout
    assert _notice_path(workspace).read_bytes() == cached_before


def test_notice_known_update_survives_ttl_and_source_loss(workspace, tmp_path):
    source = _source(tmp_path)
    _set_source(workspace, source)
    first = run_ws(workspace, "update", "notice", session=None)
    assert first.ok and first.stdout
    _set_notice_created_at(workspace, _ago(hours=72))
    cached_before = _notice_path(workspace).read_bytes()
    shutil.move(str(source), str(tmp_path / "offline-source.git"))

    again = run_ws(workspace, "update", "notice", session=None)

    assert again.ok
    assert again.stderr == ""
    assert again.stdout == first.stdout
    assert _notice_path(workspace).read_bytes() == cached_before


def test_notice_silent_when_up_to_date_or_ahead(workspace, tmp_path):
    source = _source(tmp_path)
    _set_source(workspace, source)
    _set_version(workspace, "v0.2.0")

    current = run_ws(workspace, "update", "notice", session=None)
    assert current.ok and current.stdout == "" and current.stderr == ""
    cache = _notice_cache(workspace)
    assert (cache["from_version"], cache["to_version"], cache["releases"]) == (
        "v0.2.0",
        "v0.2.0",
        [],
    )

    _set_version(workspace, "v0.3.0")
    ahead = run_ws(workspace, "update", "notice", session=None)
    assert ahead.ok and ahead.stdout == "" and ahead.stderr == ""
    assert _notice_cache(workspace)["from_version"] == "v0.2.0"

    _notice_path(workspace).unlink()
    ahead = run_ws(workspace, "update", "notice", session=None)
    assert ahead.ok and ahead.stdout == "" and ahead.stderr == ""
    cache = _notice_cache(workspace)
    assert (cache["from_version"], cache["to_version"], cache["releases"]) == (
        "v0.3.0",
        "v0.2.0",
        [],
    )


def test_notice_follows_local_version_changes(workspace, tmp_path):
    source = _make_upstream(
        tmp_path,
        [
            ("v0.1.0", {"a.txt": "one\n"}),
            ("v0.2.0", {"a.txt": "two\n"}),
            ("v0.3.0", {"a.txt": "three\n"}),
        ],
    )
    _set_source(workspace, source)
    first = run_ws(workspace, "update", "notice", session=None)
    assert first.ok
    assert first.stdout == f"update: local version v0.1.0 -> v0.3.0; {UPDATE_BANNER}\n"
    cache = _notice_cache(workspace)
    assert (cache["from_version"], cache["to_version"], cache["releases"]) == (
        "v0.1.0",
        "v0.3.0",
        ["v0.2.0", "v0.3.0"],
    )

    _set_version(workspace, "v0.2.0")
    middle = run_ws(workspace, "update", "notice", session=None)
    assert middle.ok
    assert middle.stdout == f"update: local version v0.2.0 -> v0.3.0; {UPDATE_BANNER}\n"
    cache = _notice_cache(workspace)
    assert (cache["from_version"], cache["to_version"], cache["releases"]) == (
        "v0.2.0",
        "v0.3.0",
        ["v0.3.0"],
    )

    # At the cached target version the fresh cache answers without the source.
    _set_version(workspace, "v0.3.0")
    shutil.move(str(source), str(tmp_path / "offline-source.git"))
    at_latest = run_ws(workspace, "update", "notice", session=None)
    assert at_latest.ok and at_latest.stdout == "" and at_latest.stderr == ""
    assert _notice_cache(workspace)["from_version"] == "v0.2.0"


def test_notice_labels_a_prerelease(workspace, tmp_path):
    source = _make_upstream(
        tmp_path,
        [
            ("v0.1.0", {"a.txt": "one\n"}),
            ("v0.2.0-rc.1", {"a.txt": "rc\n"}),
        ],
    )
    _set_source(workspace, source)
    result = run_ws(workspace, "update", "notice", session=None)
    assert result.ok
    assert result.stdout == (
        f"update: local version v0.1.0 -> v0.2.0-rc.1 (prerelease); {UPDATE_BANNER}\n"
    )
    assert _notice_cache(workspace)["releases"] == ["v0.2.0-rc.1"]


def test_notice_ttl_controls_refresh_and_failure_keeps_cache(workspace, tmp_path):
    source = _make_upstream(
        tmp_path,
        [
            ("v0.1.0", {"a.txt": "one\n"}),
            ("v0.2.0", {"a.txt": "two\n"}),
        ],
    )
    _set_source(workspace, source)
    first = run_ws(workspace, "update", "notice", session=None)
    assert first.ok and "v0.1.0 -> v0.2.0" in first.stdout
    _set_version(workspace, "v0.2.0")

    offline = tmp_path / "offline.git"
    shutil.move(str(source), str(offline))
    _set_notice_created_at(workspace, _ago(hours=25))
    _set_update_field(workspace, "notice_ttl_hours", "48")
    fresh = run_ws(workspace, "update", "notice", session=None)
    assert fresh.ok and fresh.stdout == "" and fresh.stderr == ""
    cached_before = _notice_path(workspace).read_bytes()

    _set_update_field(workspace, "notice_ttl_hours", "1")
    stale = run_ws(workspace, "update", "notice", session=None)
    assert stale.returncode == 2
    assert stale.stdout == ""
    assert stale.stderr == _notice_failure("network error")
    assert _notice_path(workspace).read_bytes() == cached_before
    assert _notice_cache(workspace)["from_version"] == "v0.1.0"

    # No negative record: restoring the source is retried on the very next invocation.
    shutil.move(str(offline), str(source))
    recovered = run_ws(workspace, "update", "notice", session=None)
    assert recovered.ok and recovered.stdout == "" and recovered.stderr == ""
    cache = _notice_cache(workspace)
    assert (cache["from_version"], cache["to_version"], cache["releases"]) == (
        "v0.2.0",
        "v0.2.0",
        [],
    )


def test_notice_failure_is_visible_retried_and_writes_no_cache(workspace, tmp_path):
    missing = tmp_path / "template-upstream.git"
    _set_source(workspace, missing)
    first = run_ws(workspace, "update", "notice", session=None)
    assert first.returncode == 2
    assert first.stdout == ""
    assert first.stderr == _notice_failure("network error")
    assert not _notice_path(workspace).exists()

    _make_upstream(
        tmp_path,
        [("v0.1.0", {"a.txt": "one\n"}), ("v0.2.0", {"a.txt": "two\n"})],
    )
    second = run_ws(workspace, "update", "notice", session=None)
    assert second.ok
    assert second.stderr == ""
    assert second.stdout == f"update: local version v0.1.0 -> v0.2.0; {UPDATE_BANNER}\n"
    assert _notice_cache(workspace)["schema"] == 2


def test_notice_failure_reports_short_categories(workspace, tmp_path):
    _set_source(workspace, tmp_path / "missing-upstream.git")
    missing = run_ws(workspace, "update", "notice", session=None)
    assert missing.returncode == 2
    assert missing.stderr == _notice_failure("network error")

    empty = _make_upstream(tmp_path, [], name="empty")
    _set_source(workspace, empty)
    no_tags = run_ws(workspace, "update", "notice", session=None)
    assert no_tags.returncode == 2
    assert no_tags.stdout == ""
    assert no_tags.stderr == _notice_failure("source error")
    assert not _notice_path(workspace).exists()

    source = _make_upstream(
        tmp_path,
        [("v0.1.0", {"a.txt": "one\n"}), ("v0.2.0", {"a.txt": "two\n"})],
    )
    _set_source(workspace, source)
    _set_version(workspace, "v0.1.5")
    untagged = run_ws(workspace, "update", "notice", session=None)
    assert untagged.returncode == 2
    assert untagged.stderr == _notice_failure("local version error")

    _set_version(workspace, "v0.1.0")
    _set_update_field(workspace, "notice_ttl_hours", "0")
    config = run_ws(workspace, "update", "notice", session=None)
    assert config.returncode == 2
    assert config.stderr == _notice_failure("configuration error")


def test_notice_prints_update_when_cache_cannot_be_written(workspace, tmp_path):
    _set_source(workspace, _source(tmp_path))
    _notice_path(workspace).mkdir(parents=True)
    result = run_ws(workspace, "update", "notice", session=None)
    assert result.ok, result.stderr
    assert result.stderr == ""
    assert result.stdout == f"update: local version v0.1.0 -> v0.2.0; {UPDATE_BANNER}\n"


def test_notice_ignores_corrupt_legacy_or_mismatched_cache(workspace, tmp_path):
    source = _source(tmp_path)
    _set_source(workspace, source)
    first = run_ws(workspace, "update", "notice", session=None)
    assert first.ok and first.stdout

    path = _notice_path(workspace)
    path.write_text("not = [toml\n", encoding="utf-8")
    assert run_ws(workspace, "update", "notice", session=None).stdout == first.stdout
    assert _notice_cache(workspace)["schema"] == 2

    text = path.read_text(encoding="utf-8")
    path.write_text(
        text.replace("schema = 2", 'schema = 1\nresult = "ok"', 1),
        encoding="utf-8",
    )
    assert run_ws(workspace, "update", "notice", session=None).stdout == first.stdout
    cache = _notice_cache(workspace)
    assert cache["schema"] == 2
    assert "result" not in cache

    text = path.read_text(encoding="utf-8")
    path.write_text(
        re.sub(r'(?m)^source = ".*"$', 'source = "file:///elsewhere"', text, count=1),
        encoding="utf-8",
    )
    assert run_ws(workspace, "update", "notice", session=None).stdout == first.stdout
    assert _notice_cache(workspace)["source"] == source.as_uri()

    _set_version(workspace, "v0.2.0")
    future = _ago(hours=-2)
    _set_notice_created_at(workspace, future)
    at_latest = run_ws(workspace, "update", "notice", session=None)
    assert at_latest.ok and at_latest.stdout == ""
    refreshed = _notice_cache(workspace)
    assert refreshed["from_version"] == "v0.2.0"
    assert refreshed["to_version"] == "v0.2.0"
    assert refreshed["created_at"] != future.astimezone().isoformat(timespec="seconds")


def test_notice_disabled_and_old_config_defaults(workspace, tmp_path):
    _set_source(workspace, tmp_path / "does-not-exist.git")
    _set_update_field(workspace, "notice", "false")
    disabled = run_ws(workspace, "update", "notice", session=None)
    assert disabled.ok and disabled.stdout == "" and disabled.stderr == ""
    assert not _notice_path(workspace).exists()

    source = _source(tmp_path)
    _set_source(workspace, source)
    config = workspace / "config.toml"
    text = config.read_text(encoding="utf-8")
    text, injected = re.subn(
        r"(?m)^(notice_ttl_hours = .*)$",
        r"\1\nnotice_retry_minutes = 60",
        text,
        count=1,
    )
    assert injected == 1
    for key in (
        "notice",
        "notice_ttl_hours",
        "notice_timeout_seconds",
        "git_timeout_seconds",
        "max_retries",
        "total_timeout_seconds",
    ):
        text, count = re.subn(rf"(?m)^{key} = .*\n", "", text)
        assert count == 1, key
    config.write_text(text, encoding="utf-8", newline="\n")
    checked = run_ws(workspace, "check", session=None)
    assert checked.ok, checked.stdout + checked.stderr
    old_config = run_ws(workspace, "update", "notice", session=None)
    assert old_config.ok
    assert old_config.stdout == f"update: local version v0.1.0 -> v0.2.0; {UPDATE_BANNER}\n"
    assert _notice_cache(workspace)["schema"] == 2


def test_notice_invalid_config_is_reported_and_failure_hint(workspace, tmp_path):
    _set_source(workspace, _source(tmp_path))
    _set_update_field(workspace, "notice", '"yes"')
    _set_update_field(workspace, "notice_ttl_hours", "0")
    _set_update_field(workspace, "notice_timeout_seconds", "true")
    _set_update_field(workspace, "git_timeout_seconds", "1.5")
    _set_update_field(workspace, "max_retries", "11")
    _set_update_field(workspace, "total_timeout_seconds", "0")

    checked = run_ws(workspace, "check", session=None)
    assert checked.returncode == 1
    for fragment in (
        "[tools.update].notice must be true or false",
        "[tools.update].notice_ttl_hours must be a positive integer",
        "[tools.update].notice_timeout_seconds must be a positive integer",
        "[tools.update].git_timeout_seconds must be a positive integer",
        "[tools.update].max_retries must be an integer from 0 to 10",
        "[tools.update].total_timeout_seconds must be a positive integer",
    ):
        assert fragment in checked.stdout, fragment

    notice = run_ws(workspace, "update", "notice", session=None)
    assert notice.returncode == 2
    assert notice.stdout == ""
    assert notice.stderr == _notice_failure("configuration error")
    assert not _notice_path(workspace).exists()

    status = run_ws(workspace, "update", "status", session=None)
    assert status.returncode == 2
    assert "[tools.update].git_timeout_seconds must be a positive integer" in status.stderr


def test_notice_failure_when_local_version_is_not_an_upstream_release(workspace, tmp_path):
    source = _make_upstream(
        tmp_path,
        [("v0.1.0", {"a.txt": "one\n"}), ("v0.2.0", {"a.txt": "two\n"})],
    )
    _set_source(workspace, source)
    _set_version(workspace, "v0.1.5")
    notice = run_ws(workspace, "update", "notice", session=None)
    assert notice.returncode == 2
    assert notice.stdout == ""
    assert notice.stderr == _notice_failure("local version error")
    assert not _notice_path(workspace).exists()
    status = run_ws(workspace, "update", "status", session=None)
    assert status.returncode == 2
    assert "not an annotated release tag" in status.stderr


def test_download_success_messages_are_scoped_and_short(workspace, tmp_path):
    _set_source(workspace, _source(tmp_path))
    result = run_ws(workspace, "update", "download", session=None)
    assert result.ok, result.stderr
    assert result.stderr == ""
    assert result.stdout == (
        "update: downloaded template snapshots v0.1.0 -> v0.2.0\n"
        "bundle: tmp/cache/update/v0.2.0/\n"
        "read: tmp/cache/update/v0.2.0/update.toml; follow docs/how-to/apply-template-update.md\n"
        "nothing tracked was changed\n"
    )
    status = run_ws(workspace, "update", "status", session=None)
    assert status.ok
    assert "run `python tools/tools.py update download` to fetch from/to snapshots into tmp\n" in status.stdout
    assert "Run `" not in status.stdout


def test_notice_command_surface_and_arguments(workspace):
    import json

    spec = run_ws(workspace, "spec", session=None)
    assert spec.ok, spec.stderr
    update = next(tool for tool in json.loads(spec.stdout)["tools"] if tool["name"] == "update")
    notice = next(command for command in update["commands"] if command["path"] == ["notice"])
    assert notice == {
        "path": ["notice"],
        "summary": "Print a cached notice when a newer template release is available.",
        "params": [],
        "mutates": True,
        "requires_session": False,
    }
    assert [command["path"] for command in update["commands"]] == [
        ["status"],
        ["download"],
        ["notice"],
    ]
    helped = run_ws(workspace, "update", "notice", "--help", session=None)
    assert helped.ok
    assert "Print a cached notice" in helped.stdout
    extra = run_ws(workspace, "update", "notice", "unexpected", session=None)
    assert extra.returncode == 2
    assert "update notice: takes no arguments" in extra.stderr


def test_notice_and_git_timeouts_come_from_config(workspace, monkeypatch):
    sys.path.insert(0, str(ROOT / "tools"))
    spec = importlib.util.spec_from_file_location(
        "ws_update_notice_unit", ROOT / "tools" / "update" / "update.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["ws_update_notice_unit"] = module
    spec.loader.exec_module(module)

    sys.path.insert(0, str(ROOT / "tools" / "host"))
    import host_core

    config = tomllib.loads((workspace / "config.toml").read_text(encoding="utf-8"))
    config["tools"]["update"].update(
        {
            "source": "file:///not-used",
            "notice_timeout_seconds": 3,
            "git_timeout_seconds": 7,
        }
    )
    now = datetime.now(timezone.utc)
    ctx = SimpleNamespace(
        root=workspace,
        config=config,
        host=SimpleNamespace(fs=host_core.FileSystem(workspace)),
        now_stamp=lambda: now.astimezone().isoformat(timespec="seconds"),
        now_utc=lambda: now,
    )

    seen: dict[str, int] = {}

    def fake_remote(source, *, timeout, max_retries=None, budget=None):
        seen["git"] = timeout
        seen["git_retries"] = max_retries
        seen["git_budget"] = budget.total_seconds if budget is not None else None
        return {"v0.1.0": "a" * 40, "v0.2.0": "b" * 40}

    monkeypatch.setattr(module, "_remote_tags", fake_remote)
    local, source, tags, latest, state, releases = module._inspect(ctx)
    assert seen["git"] == 7
    assert seen["git_retries"] == 1
    assert seen["git_budget"] == 360
    assert state == "update available"

    def fake_inspect(context, *, timeout, max_retries=None, budget=None):
        seen["notice"] = timeout
        seen["notice_retries"] = max_retries
        seen["notice_budget"] = budget.total_seconds if budget is not None else None
        return local, source, tags, latest, "update available", releases

    monkeypatch.setattr(module, "_inspect", fake_inspect)
    assert module.cmd_notice(ctx, []) == 0
    assert seen["notice"] == 3
    assert seen["notice_retries"] == 1
    assert seen["notice_budget"] == 360
    assert module._notice_failure_reason(module.lib.UsageError("git ls-remote timed out")) == "network timeout"
    assert (
        module._notice_failure_reason(
            module.lib.UsageError("source has no annotated SemVer release tags")
        )
        == "source error"
    )
    assert module._notice_failure_reason(module.lib.UsageError("unexpected detail")) == "source error"

    class Completed:
        returncode = 0
        stdout = ""
        stderr = ""

    def fake_run(args, **kwargs):
        seen["subprocess"] = kwargs["timeout"]
        return Completed()

    monkeypatch.setattr(module.subprocess, "run", fake_run)
    assert module._git(["ls-remote", "source"], timeout=5) == ""
    assert seen["subprocess"] == 5


def _load_update_module(name: str):
    sys.path.insert(0, str(ROOT / "tools"))
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / "update" / "update.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _install_fake_clock(module, monkeypatch, *, start: float = 0.0):
    now = [start]
    pauses: list[float] = []

    def pause(seconds: float) -> None:
        pauses.append(seconds)
        now[0] += seconds

    monkeypatch.setattr(module, "_now_monotonic", lambda: now[0])
    monkeypatch.setattr(module, "_pause", pause)
    return now, pauses


def test_network_retry_uses_max_retries_and_shared_budget(monkeypatch):
    module = _load_update_module("ws_update_retry_unit")
    now, pauses = _install_fake_clock(module, monkeypatch)
    budget = module._NetworkBudget(360)
    calls: list[float] = []

    def operation(timeout: float) -> str:
        calls.append(timeout)
        if len(calls) < 3:
            raise module.lib.UsageError("git ls-remote failed: expected flush after ref listing")
        return "ok"

    result = module._with_network_retry(
        operation,
        budget=budget,
        per_attempt_timeout=120,
        max_retries=2,
    )
    assert result == "ok"
    assert calls == [120.0, 120.0, 120.0]
    assert pauses == [1.0, 1.0]
    assert now[0] == 2.0

    calls.clear()
    pauses.clear()
    now[0] = 0.0

    def fail_once(timeout: float) -> None:
        calls.append(timeout)
        raise module.lib.UsageError("git ls-remote failed: expected flush after ref listing")

    with pytest.raises(module.lib.UsageError, match="expected flush"):
        module._with_network_retry(
            fail_once,
            budget=module._NetworkBudget(360),
            per_attempt_timeout=120,
            max_retries=0,
        )
    assert calls == [120.0]
    assert pauses == []


def test_network_retry_counts_timeouts_against_per_attempt_and_total_budget(monkeypatch):
    module = _load_update_module("ws_update_timeout_retry_unit")
    now, pauses = _install_fake_clock(module, monkeypatch)
    budget = module._NetworkBudget(15)
    calls: list[float] = []

    def timed_out(timeout: float) -> None:
        calls.append(timeout)
        now[0] += timeout
        raise module.lib.UsageError("git ls-remote timed out")

    with pytest.raises(module.lib.UsageError, match="network operation timed out after 15s"):
        module._with_network_retry(
            timed_out,
            budget=budget,
            per_attempt_timeout=10,
            max_retries=5,
        )
    assert calls == [10.0, 4.0]
    assert pauses == [1.0]
    assert now[0] == 15.0
    assert module._notice_failure_reason(module._deadline_exceeded(15)) == "network timeout"


def test_remote_tags_retries_transient_attempt_then_parses(monkeypatch):
    module = _load_update_module("ws_update_remote_retry_unit")
    _now, pauses = _install_fake_clock(module, monkeypatch)
    calls: list[float] = []

    def fake_git(args, *, timeout):
        calls.append(timeout)
        if len(calls) == 1:
            raise module.lib.UsageError("git ls-remote failed: Recv failure: Connection was reset")
        return (
            f"{'a' * 40}\trefs/tags/v0.1.0\n"
            f"{'b' * 40}\trefs/tags/v0.1.0^{{}}\n"
        )

    monkeypatch.setattr(module, "_git", fake_git)
    tags = module._remote_tags(
        "source",
        timeout=10,
        max_retries=1,
        budget=module._NetworkBudget(360),
    )
    assert tags == {"v0.1.0": "b" * 40}
    assert calls == [10.0, 10.0]
    assert pauses == [1.0]


def test_clone_snapshot_retries_partial_clone_and_validates_once(workspace, tmp_path, monkeypatch):
    module = _load_update_module("ws_update_clone_retry_unit")
    _now, pauses = _install_fake_clock(module, monkeypatch)
    destination = tmp_path / "clone"
    calls: list[str] = []
    commit = "a" * 40

    def fake_git(args, *, timeout):
        if args[0] == "-c":
            calls.append("clone")
            destination.mkdir(parents=True, exist_ok=True)
            (destination / ".git").mkdir(exist_ok=True)
            (destination / "VERSION").write_text("v0.1.0\n", encoding="utf-8")
            if len(calls) == 1:
                raise module.lib.UsageError("git clone failed: Recv failure: Connection was reset")
            return ""
        if args[0] == "-C":
            calls.append("rev-parse")
            return commit + "\n"
        raise AssertionError(args)

    monkeypatch.setattr(module, "_git", fake_git)
    module._clone_snapshot(
        "source",
        "v0.1.0",
        commit,
        destination,
        timeout=120,
        max_retries=1,
        budget=module._NetworkBudget(360),
    )
    assert calls == ["clone", "clone", "rev-parse"]
    assert pauses == [1.0]
    assert not (destination / ".git").exists()
    assert (destination / "VERSION").read_text(encoding="utf-8") == "v0.1.0\n"

    # A mismatch after a successful clone is a validation failure, not a retryable attempt.
    calls.clear()
    pauses.clear()
    destination2 = tmp_path / "clone2"
    bad = _load_update_module("ws_update_clone_validation_unit")
    _install_fake_clock(bad, monkeypatch)

    def fake_bad_git(args, *, timeout):
        if args[0] == "-c":
            calls.append("clone")
            destination2.mkdir(parents=True)
            (destination2 / ".git").mkdir()
            (destination2 / "VERSION").write_text("v0.1.0\n", encoding="utf-8")
            return ""
        if args[0] == "-C":
            calls.append("rev-parse")
            return "b" * 40 + "\n"
        raise AssertionError(args)

    monkeypatch.setattr(bad, "_git", fake_bad_git)
    with pytest.raises(bad.lib.UsageError, match="expected"):
        bad._clone_snapshot(
            "source",
            "v0.1.0",
            commit,
            destination2,
            timeout=120,
            max_retries=2,
            budget=bad._NetworkBudget(360),
        )
    assert calls == ["clone", "rev-parse"]
    assert pauses == []


def test_download_shares_one_network_budget_across_inspect_and_clones(
    workspace, monkeypatch
):
    module = _load_update_module("ws_update_download_budget_unit")
    sys.path.insert(0, str(ROOT / "tools" / "host"))
    import host_core

    config = tomllib.loads((workspace / "config.toml").read_text(encoding="utf-8"))
    now = datetime.now(timezone.utc)
    ctx = SimpleNamespace(
        root=workspace,
        config=config,
        host=SimpleNamespace(fs=host_core.FileSystem(workspace)),
        now_stamp=lambda: now.astimezone().isoformat(timespec="seconds"),
        now_utc=lambda: now,
    )
    local = module._local_version(ctx)
    latest = module._parse_version("v0.2.0")
    budgets: list[object] = []

    def fake_inspect(context, *, timeout, max_retries=None, budget=None):
        budgets.append(budget)
        return local, "source", {local.tag: "a" * 40, latest.tag: "b" * 40}, latest, "update available", [latest]

    def fake_clone(source, tag, commit, destination, *, timeout, max_retries=None, budget=None):
        budgets.append(budget)
        destination.mkdir(parents=True)
        (destination / "VERSION").write_text(tag + "\n", encoding="utf-8")
        (destination / "file.txt").write_text(tag + "\n", encoding="utf-8")

    monkeypatch.setattr(module, "_inspect", fake_inspect)
    monkeypatch.setattr(module, "_clone_snapshot", fake_clone)
    result = module.cmd_download(ctx, [])
    assert result == 0
    assert len(budgets) == 3
    assert budgets[0] is budgets[1] is budgets[2]
    assert budgets[0].total_seconds == 360
