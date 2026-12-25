import tomllib

from tests.support import run_ws, tool_names


def optional_tools(workspace) -> set[str]:
    names: set[str] = set()
    for manifest in (workspace / "tools").glob("*/tool.toml"):
        with manifest.open("rb") as handle:
            data = tomllib.load(handle)
        if data.get("optional") is True:
            names.add(data["name"])
    return names


def test_optional_tools_are_absent_by_default(workspace):
    optional = optional_tools(workspace)
    assert optional, "the template should ship at least one optional tool"

    visible = tool_names(workspace)

    assert optional.isdisjoint(visible)
    assert "handbook" in visible
    result = run_ws(workspace, "check", session=None)
    assert result.ok, result.stdout + result.stderr


def test_optional_areas_are_absent_by_default(workspace):
    assert not (workspace / ".agents" / "handbook").exists()
    assert not (workspace / ".agents" / "identity").exists()
    assert not (workspace / ".agents" / "memory").exists()


def test_handbook_is_required_not_optional(workspace):
    assert "handbook" not in optional_tools(workspace)
    assert "handbook" in tool_names(workspace)
