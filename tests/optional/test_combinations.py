import json

from tests.support import enable, fill_card, identity_id, run_ws, write_memory_entry


def spec(workspace):
    result = run_ws(workspace, "spec", session=None)
    assert result.ok, result.stderr
    return {tool["name"] for tool in json.loads(result.stdout)["tools"]}


def test_both_optional_tools_disabled(workspace):
    assert "identity" not in spec(workspace)
    assert "memory" not in spec(workspace)
    assert not (workspace / ".agents" / "identity").exists()
    assert not (workspace / ".agents" / "memory").exists()
    result = run_ws(workspace, "check", session=None)
    assert result.ok, result.stdout + result.stderr


def test_identity_enabled_memory_disabled(workspace):
    enable(workspace, "identity")
    assert run_ws(workspace, "state", "fold", session=None).ok
    created = run_ws(workspace, "identity", "new", "--display", "Test actor", session=None)
    identity = identity_id(created)
    fill_card(workspace, identity)

    assert "identity" in spec(workspace)
    assert "memory" not in spec(workspace)
    assert not (workspace / ".agents" / "memory").exists()
    assert run_ws(workspace, "identity", "check", session=None).ok
    result = run_ws(workspace, "check", session=None)
    assert result.ok, result.stdout + result.stderr


def test_memory_enabled_identity_disabled(workspace):
    enable(workspace, "memory")
    assert run_ws(workspace, "memory", "index", session=None).ok
    write_memory_entry(workspace, "test-memory", "A test claim")
    assert run_ws(workspace, "memory", "index", session=None).ok

    assert "memory" in spec(workspace)
    assert "identity" not in spec(workspace)
    assert not (workspace / ".agents" / "identity").exists()
    assert run_ws(workspace, "memory", "check", session=None).ok
    result = run_ws(workspace, "check", session=None)
    assert result.ok, result.stdout + result.stderr


def test_both_optional_tools_enabled(workspace):
    enable(workspace, "identity")
    enable(workspace, "memory")
    assert run_ws(workspace, "state", "fold", session=None).ok
    created = run_ws(workspace, "identity", "new", "--display", "Test actor", session=None)
    identity = identity_id(created)
    fill_card(workspace, identity)
    assert run_ws(workspace, "memory", "index", session=None).ok
    write_memory_entry(workspace, "test-memory", "A test claim")
    assert run_ws(workspace, "memory", "index", session=None).ok

    assert {"identity", "memory"} <= spec(workspace)
    assert run_ws(workspace, "identity", "check", session=None).ok
    assert run_ws(workspace, "memory", "check", session=None).ok
    result = run_ws(workspace, "check", session=None)
    assert result.ok, result.stdout + result.stderr
