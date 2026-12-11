from tests.support import fill_handoff, fill_task, run_ws, task_id


def test_handoff_claim_by_successor(workspace):
    result = run_ws(workspace, "state", "task", "new", "--title", "Handoff task", session="session-a")
    task = task_id(result)
    fill_task(workspace, task)
    assert run_ws(workspace, "state", "task", "claim", task, session="session-a").ok

    result = run_ws(
        workspace,
        "state",
        "handoff",
        "new",
        task,
        "--title",
        "Relay the task",
        session="session-a",
    )
    assert result.ok, result.stderr
    handoff = result.stdout.strip().splitlines()[-1]
    fill_handoff(workspace, handoff)

    result = run_ws(workspace, "state", "handoff", "claim", handoff, session="session-b")
    assert result.ok, result.stderr
    assert run_ws(workspace, "state", "fold", session=None).ok
    assert run_ws(workspace, "state", "check", session=None).ok
    history = run_ws(workspace, "state", "read", "history", session=None)
    assert handoff in history.stdout
    assert "[claimed]" in history.stdout


def test_handoff_dismiss(workspace):
    result = run_ws(workspace, "state", "task", "new", "--title", "Dismissed handoff", session="session-a")
    task = task_id(result)
    fill_task(workspace, task)
    assert run_ws(workspace, "state", "task", "claim", task, session="session-a").ok

    result = run_ws(
        workspace,
        "state",
        "handoff",
        "new",
        task,
        "--title",
        "Temporary relay",
        session="session-a",
    )
    assert result.ok, result.stderr
    handoff = result.stdout.strip().splitlines()[-1]
    fill_handoff(workspace, handoff)

    result = run_ws(
        workspace, "state", "handoff", "dismiss", handoff, "--reason", "not needed", session="session-a"
    )
    assert result.ok, result.stderr
    assert run_ws(workspace, "state", "fold", session=None).ok
    assert run_ws(workspace, "state", "check", session=None).ok
    assert "[dismissed]" in run_ws(workspace, "state", "read", "history", session=None).stdout

