"""The real process boundary: entry, cwd, session env, stdio and parity.

The rest of the behavior suite runs the same kernel in-process. These tests keep the
process adapter honest: a fresh interpreter, the real ``tools/tools.py`` entry and
actual process exit/output behavior.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from tests.support import run_ws

pytestmark = pytest.mark.process


def _read_only_snapshot(root: Path) -> dict[str, bytes]:
    files: dict[str, bytes] = {}
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(root)
        if relative.parts and relative.parts[0] == "tmp":
            continue
        files[relative.as_posix()] = path.read_bytes()
    return files


def test_real_entry_version_does_not_load_tools(workspace):
    broken = workspace / "tools" / "zzz-broken"
    broken.mkdir()
    (broken / "tool.toml").write_text("this is not valid toml = [\n", encoding="utf-8")

    result = run_ws(workspace, "--version", session=None, real_cli=True)

    assert result.ok, result.stderr
    version = (workspace / "VERSION").read_text(encoding="utf-8").strip()
    assert result.stdout.strip() == f"workspace {version}"


def test_real_entry_runs_from_an_unrelated_working_directory(workspace, tmp_path):
    result = run_ws(workspace, "--help", session="session-real", real_cli=True, cwd=tmp_path)

    assert result.ok, result.stderr
    assert f"root:    {workspace.resolve()}" in result.stdout
    assert "session: session-real" in result.stdout


def test_real_entry_binds_the_configured_session_environment(workspace):
    result = run_ws(
        workspace,
        "--help",
        session=None,
        env={"WORKSPACE_SESSION_ID": "session-env-real"},
        real_cli=True,
    )

    assert result.ok, result.stderr
    assert "session: session-env-real" in result.stdout


def test_inprocess_and_real_cli_agree_on_read_only_success(workspace):
    for args in (
        ("--version",),
        ("spec",),
        ("startup",),
        ("finish",),
        ("--help",),
        ("state", "read"),
        ("handbook", "list"),
        ("check",),
    ):
        in_process = run_ws(workspace, *args, session=None)
        real = run_ws(workspace, *args, session=None, real_cli=True)
        assert (in_process.returncode, in_process.stdout, in_process.stderr) == (
            real.returncode,
            real.stdout,
            real.stderr,
        ), f"in-process/real mismatch for {args!r}"


def test_inprocess_and_real_cli_agree_on_failures_without_writes(workspace):
    before = _read_only_snapshot(workspace)
    for args in (
        ("no-such-tool",),
        ("handbook", "archive", "HBK0000000000000000"),
        ("tmp", "list", "unexpected"),
    ):
        in_process = run_ws(workspace, *args, session=None)
        real = run_ws(workspace, *args, session=None, real_cli=True)
        assert in_process.returncode != 0
        assert (in_process.returncode, in_process.stdout, in_process.stderr) == (
            real.returncode,
            real.stdout,
            real.stderr,
        ), f"in-process/real failure mismatch for {args!r}"
    assert _read_only_snapshot(workspace) == before


def test_real_cli_process_exit_is_observable(workspace):
    completed = subprocess.run(
        [sys.executable, "-B", str(workspace / "tools" / "tools.py"), "--version"],
        cwd=str(workspace),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )

    assert completed.returncode == 0
    assert completed.stdout.strip().startswith("workspace ")
    assert completed.stderr == ""
