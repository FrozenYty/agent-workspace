import json

from tests.support import enable, run_ws


def _help_tools(workspace) -> list[str]:
    result = run_ws(workspace, "--help", session=None)
    assert result.ok, result.stderr
    lines = result.stdout.splitlines()
    start = lines.index("Commands:") + 1
    names = []
    for line in lines[start:]:
        if line.strip():
            names.append(line.split()[0])
    return names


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


def test_spec_and_help_use_canonical_tool_order(workspace):
    required = ["host", "check", "state", "tmp"]
    spec = json.loads(run_ws(workspace, "spec", session=None).stdout)
    assert [tool["name"] for tool in spec["tools"]] == required
    assert _help_tools(workspace) == required

    for tool in ("handbook", "identity", "memory"):
        enable(workspace, tool)
    expected = required + ["handbook", "identity", "memory"]
    spec = json.loads(run_ws(workspace, "spec", session=None).stdout)
    assert [tool["name"] for tool in spec["tools"]] == expected
    assert _help_tools(workspace) == expected


def test_unknown_tool_is_a_usage_error(workspace):
    result = run_ws(workspace, "no-such-tool", session=None)
    assert result.returncode == 2
    assert "unknown tool" in result.stderr
