from __future__ import annotations

import importlib.util
import re
import subprocess
import sys
import tomllib
from pathlib import Path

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
) -> Path:
    repo = tmp_path / "template-source"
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
    bare = tmp_path / "template-upstream.git"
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
    assert "update: VERSION" in checked.stdout

    _set_version(workspace, "v0.1.0")
    config = workspace / "config.toml"
    config.write_text(
        config.read_text(encoding="utf-8").replace(
            '[tools.update]\nsource = "' + (tmp_path / "does-not-exist.git").as_uri() + '"\n\n',
            "",
        ),
        encoding="utf-8",
        newline="\n",
    )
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
