import json

from tests.support import run_ws


def test_version_is_printed_without_loading_tools(workspace):
    result = run_ws(workspace, "--version", session=None)
    assert result.ok, result.stderr
    assert result.stdout.strip() == "workspace 0.1.0"


def test_help_lists_core_tools_and_session(workspace):
    result = run_ws(workspace, "--help", session="session-help")
    assert result.ok, result.stderr
    assert "workspace — the workspace root command" in result.stdout
    assert "session: session-help" in result.stdout
    for tool in ("check", "host", "state", "tmp"):
        assert tool in result.stdout


def test_spec_has_version_and_tools(workspace):
    result = run_ws(workspace, "spec", session=None)
    assert result.ok, result.stderr
    data = json.loads(result.stdout)
    assert data["root"] == "workspace"
    assert data["version"] == "0.1.0"
    names = {entry["name"] for entry in data["tools"]}
    assert {"check", "host", "state", "tmp"} <= names
    assert "identity" not in names
    assert "memory" not in names


def test_unknown_tool_is_a_usage_error(workspace):
    result = run_ws(workspace, "no-such-tool", session=None)
    assert result.returncode == 2
    assert "unknown tool" in result.stderr
