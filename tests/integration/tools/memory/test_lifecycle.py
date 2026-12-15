from tests.support import enable, run_ws, write_memory_entry

NAME = "test-lifecycle-entry"


def test_memory_lifecycle(workspace):
    enable(workspace, "memory")
    assert run_ws(workspace, "memory", "index", session=None).ok
    write_memory_entry(workspace, NAME, "Test lifecycle")
    assert run_ws(workspace, "memory", "index", session=None).ok
    assert run_ws(workspace, "memory", "check", session=None).ok

    assert run_ws(workspace, "memory", "verify", NAME, session="session-a").ok
    assert run_ws(
        workspace,
        "memory",
        "use",
        NAME,
        "--decision",
        "use the lifecycle",
        "--evidence",
        "pytest -> passed",
        session="session-a",
    ).ok
    assert run_ws(workspace, "memory", "retire", NAME, "--reason", "superseded", session="session-a").ok
    assert NAME in run_ws(workspace, "memory", "list", "--retired", session=None).stdout
    assert run_ws(workspace, "memory", "revive", NAME, session="session-a").ok
    assert run_ws(workspace, "memory", "verify", NAME, session="session-a").ok
    assert run_ws(workspace, "memory", "reverify", NAME, session="session-a").ok
    assert run_ws(workspace, "memory", "revise", NAME, session="session-a").ok
    assert run_ws(workspace, "memory", "check", "--all", session=None).ok
    assert NAME in run_ws(workspace, "memory", "list", session=None).stdout
    assert "agent" in run_ws(workspace, "memory", "sources", session=None).stdout
    assert NAME in run_ws(workspace, "memory", "search", "silent", session="session-a").stdout
