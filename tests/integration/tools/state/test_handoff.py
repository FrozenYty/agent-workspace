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


def test_the_newest_pending_handoff_is_the_one_with_the_highest_id(workspace):
    result = run_ws(workspace, "state", "task", "new", "--title", "Ordered handoffs", session="session-a")
    task = task_id(result)
    fill_task(workspace, task)
    assert run_ws(workspace, "state", "task", "claim", task, session="session-a").ok

    first = run_ws(
        workspace,
        "state",
        "handoff",
        "new",
        task,
        "--title",
        "First relay",
        session="session-a",
    )
    assert first.ok, first.stderr
    first_id = first.stdout.strip().splitlines()[-1]
    fill_handoff(workspace, first_id)

    second = run_ws(
        workspace,
        "state",
        "handoff",
        "new",
        task,
        "--title",
        "Second relay",
        session="session-a",
    )
    assert second.ok, second.stderr
    second_id = second.stdout.strip().splitlines()[-1]
    fill_handoff(workspace, second_id)

    assert run_ws(workspace, "state", "fold", session=None).ok
    current = run_ws(workspace, "state", "read", "current", session=None).stdout
    assert second_id in current
    assert first_id not in current
