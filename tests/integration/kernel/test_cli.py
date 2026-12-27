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


def _add_tool(workspace, name: str, *, optional: bool = False, base_order: int | None = None) -> None:
    directory = workspace / "tools" / name
    directory.mkdir()
    lines = [
        "schema = 1",
        f'name = "{name}"',
        f'summary = "Temporary {name} tool."',
        f'entry = "{name}.py"',
        'protocol = "none"',
    ]
    if optional:
        lines.append("optional = true")
    if base_order is not None:
        lines.append(f"base_order = {base_order}")
    lines.extend(
        [
            "",
            "[[commands]]",
            'path = ["ping"]',
            'summary = "Answer ping."',
            "mutates = false",
            "requires_session = false",
        ]
    )
    directory.joinpath("tool.toml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    directory.joinpath(f"{name}.py").write_text(
        "def ping(ctx, argv):\n    return 0\n\nHANDLERS = {('ping',): ping}\n",
        encoding="utf-8",
    )
    directory.joinpath("README.md").write_text(f"# {name}\n", encoding="utf-8")


def test_version_is_printed_without_loading_tools(workspace):
    result = run_ws(workspace, "--version", session=None)
    assert result.ok, result.stderr
    version = (workspace / "VERSION").read_text(encoding="utf-8").strip()
    assert result.stdout.strip() == f"workspace {version}"


def test_version_surfaces_follow_the_root_version_file(workspace):
    (workspace / "VERSION").write_text("v0.7.3-rc.2\n", encoding="utf-8")
    result = run_ws(workspace, "--version", session=None)
    assert result.ok, result.stderr
    assert result.stdout.strip() == "workspace v0.7.3-rc.2"
    spec = run_ws(workspace, "spec", session=None)
    assert spec.ok, spec.stderr
    assert json.loads(spec.stdout)["version"] == "v0.7.3-rc.2"


def test_version_surfaces_report_a_missing_or_invalid_version(workspace):
    path = workspace / "VERSION"
    for value in (None, "v0.1", "v0.1.0-01"):
        if value is None:
            path.unlink()
        else:
            path.write_text(value + "\n", encoding="utf-8")
        result = run_ws(workspace, "--version", session=None)
        assert result.returncode == 2
        assert "version" in result.stderr.lower()


def test_help_lists_core_tools_and_session(workspace):
    result = run_ws(workspace, "--help", session="session-help")
    assert result.ok, result.stderr
    assert "workspace — the workspace root command" in result.stdout
    assert "session: session-help" in result.stdout
    for tool in ("check", "handbook", "host", "state", "tmp"):
        assert tool in result.stdout


def test_spec_has_version_and_tools(workspace):
    result = run_ws(workspace, "spec", session=None)
    assert result.ok, result.stderr
    data = json.loads(result.stdout)
    assert data["root"] == "workspace"
    assert data["version"] == (workspace / "VERSION").read_text(encoding="utf-8").strip()
    names = {entry["name"] for entry in data["tools"]}
    assert {"check", "handbook", "host", "state", "tmp", "update"} <= names
    assert "identity" not in names
    assert "memory" not in names


def test_spec_and_help_use_canonical_tool_order(workspace):
    required = ["host", "check", "handbook", "state", "tmp", "update"]
    spec = json.loads(run_ws(workspace, "spec", session=None).stdout)
    assert [tool["name"] for tool in spec["tools"]] == required
    assert _help_tools(workspace) == required

    for tool in ("identity", "memory"):
        enable(workspace, tool)
    expected = required + ["identity", "memory"]
    spec = json.loads(run_ws(workspace, "spec", session=None).stdout)
    assert [tool["name"] for tool in spec["tools"]] == expected
    assert _help_tools(workspace) == expected


def test_new_tools_insert_by_foundation_order_and_name(workspace):
    for tool in ("identity", "memory"):
        enable(workspace, tool)
    _add_tool(workspace, "audit", optional=False)
    _add_tool(workspace, "aaa", optional=True)
    _add_tool(workspace, "gate", base_order=15, optional=False)
    config = workspace / "config.toml"
    config.write_text(
        config.read_text(encoding="utf-8") + "\n[tools.aaa]\nenabled = true\n",
        encoding="utf-8",
    )
    expected = [
        "host",
        "gate",
        "check",
        "audit",
        "handbook",
        "state",
        "tmp",
        "update",
        "aaa",
        "identity",
        "memory",
    ]
    spec = json.loads(run_ws(workspace, "spec", session=None).stdout)
    assert [tool["name"] for tool in spec["tools"]] == expected
    assert _help_tools(workspace) == expected


def test_base_order_is_only_for_required_foundation_tools(workspace):
    _add_tool(workspace, "bad-base", optional=True, base_order=15)
    result = run_ws(workspace, "spec", session=None)
    assert result.returncode == 2
    assert "base_order is only for required tools" in result.stderr


def test_duplicate_base_order_is_rejected(workspace):
    _add_tool(workspace, "second-base", base_order=10)
    result = run_ws(workspace, "spec", session=None)
    assert result.returncode == 2
    assert "base_order 10 is already used by host" in result.stderr


def test_unknown_tool_is_a_usage_error(workspace):
    result = run_ws(workspace, "no-such-tool", session=None)
    assert result.returncode == 2
    assert result.stderr == (
        "workspace: unknown tool 'no-such-tool'; try `python tools/tools.py --help`\n"
    )


def test_unknown_command_is_a_usage_error_without_a_duplicate_root(workspace):
    result = run_ws(workspace, "host", "bogus", session=None)
    assert result.returncode == 2
    assert result.stderr == "workspace: host: unknown command 'bogus'\n"
