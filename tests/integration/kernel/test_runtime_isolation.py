"""Root injection must not leave process-global state between workspaces or calls."""

from __future__ import annotations

import os

from tests.support import copy_workspace, enable, run_ws, tool_names


def test_two_roots_do_not_share_tool_configuration_or_data(tmp_path):
    first = copy_workspace(tmp_path / "first")
    second = copy_workspace(tmp_path / "second")

    enable(first, "memory")
    assert "memory" in tool_names(first)
    assert "memory" not in tool_names(second)

    created = run_ws(
        first,
        "handbook",
        "new",
        "--title",
        "First root policy",
        "--key",
        "first-root",
        "--when",
        "When proving two roots have separate data.",
        session=None,
    )
    assert created.ok, created.stderr

    first_list = run_ws(first, "handbook", "list", session=None)
    second_list = run_ws(second, "handbook", "list", session=None)
    assert first_list.ok and second_list.ok
    assert "First root policy" in first_list.stdout
    assert "First root policy" not in second_list.stdout

    # A second pass through the first root still sees its own configuration and data.
    assert "memory" in tool_names(first)
    assert "memory" not in tool_names(second)
    assert "First root policy" in run_ws(first, "handbook", "list", session=None).stdout


def test_world_changes_are_visible_on_the_next_invocation(workspace):
    assert "identity" not in tool_names(workspace)
    enable(workspace, "identity")
    assert "identity" in tool_names(workspace)

    config = workspace / "config.toml"
    text = config.read_text(encoding="utf-8")
    assert 'name = "generic"' in text
    config.write_text(text.replace('name = "generic"', 'name = "fresh-world"', 1), encoding="utf-8")
    help_result = run_ws(workspace, "--help", session=None)
    assert help_result.ok
    assert "host:    fresh-world" in help_result.stdout

    created = run_ws(
        workspace,
        "handbook",
        "new",
        "--title",
        "Visible next call",
        "--key",
        "visible-next-call",
        "--when",
        "When proving the next call re-reads the workspace.",
        session=None,
    )
    assert created.ok, created.stderr
    listed = run_ws(workspace, "handbook", "list", session=None)
    assert "Visible next call" in listed.stdout

    version = workspace / "VERSION"
    version.write_text("v9.8.7\n", encoding="utf-8")
    assert run_ws(workspace, "--version", session=None).stdout.strip() == "workspace v9.8.7"


def test_session_overlay_does_not_leak_or_mutate_process_environment(workspace):
    before_env = dict(os.environ)
    before_cwd = os.getcwd()

    with_session = run_ws(workspace, "--help", session="session-isolated")
    assert with_session.ok
    assert "session: session-isolated" in with_session.stdout

    without_session = run_ws(workspace, "--help", session=None)
    assert without_session.ok
    assert "session-isolated" not in without_session.stdout
    assert "session: (unavailable" in without_session.stdout

    assert dict(os.environ) == before_env
    assert os.getcwd() == before_cwd
