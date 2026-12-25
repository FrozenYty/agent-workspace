from tests.support import (
    enable,
    fill_card,
    identity_id,
    run_ws,
    tool_names,
    write_memory_entry,
)


def test_identity_enabled_memory_disabled(workspace):
    enable(workspace, "identity")
    assert run_ws(workspace, "state", "fold", session=None).ok
    created = run_ws(workspace, "identity", "new", "--display", "Test actor", session=None)
    identity = identity_id(created)
    fill_card(workspace, identity)

    visible = tool_names(workspace)
    assert "handbook" in visible
    assert "identity" in visible
    assert "memory" not in visible
    assert not (workspace / ".agents" / "memory").exists()
    assert run_ws(workspace, "identity", "check", session=None).ok
    result = run_ws(workspace, "check", session=None)
    assert result.ok, result.stdout + result.stderr


def test_memory_enabled_identity_disabled(workspace):
    enable(workspace, "memory")
    assert run_ws(workspace, "memory", "index", session=None).ok
    write_memory_entry(workspace, "test-memory", "A test claim")
    assert run_ws(workspace, "memory", "index", session=None).ok

    visible = tool_names(workspace)
    assert "memory" in visible
    assert "identity" not in visible
    assert not (workspace / ".agents" / "identity").exists()
    assert run_ws(workspace, "memory", "check", session=None).ok
    result = run_ws(workspace, "check", session=None)
    assert result.ok, result.stdout + result.stderr


def test_identity_and_memory_enabled(workspace):
    enable(workspace, "identity")
    enable(workspace, "memory")
    assert run_ws(workspace, "state", "fold", session=None).ok
    created = run_ws(workspace, "identity", "new", "--display", "Test actor", session=None)
    identity = identity_id(created)
    fill_card(workspace, identity)
    assert run_ws(workspace, "memory", "index", session=None).ok
    write_memory_entry(workspace, "test-memory", "A test claim")
    assert run_ws(workspace, "memory", "index", session=None).ok

    visible = tool_names(workspace)
    assert {"identity", "memory"} <= visible
    assert run_ws(workspace, "identity", "check", session=None).ok
    assert run_ws(workspace, "memory", "check", session=None).ok
    result = run_ws(workspace, "check", session=None)
    assert result.ok, result.stdout + result.stderr
