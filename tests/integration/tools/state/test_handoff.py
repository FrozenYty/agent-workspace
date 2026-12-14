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

    assert run_ws(workspace, "state", "fold", session=None).ok
    current = run_ws(workspace, "state", "read", "current", session=None).stdout
    current_line = next(line for line in current.splitlines() if handoff in line)
    assert "— Relay the task" in current_line
    assert "Handoff task" not in current_line

    result = run_ws(workspace, "state", "handoff", "claim", handoff, session="session-b")
    assert result.ok, result.stderr
    assert run_ws(workspace, "state", "fold", session=None).ok
    assert run_ws(workspace, "state", "check", session=None).ok
    history = run_ws(workspace, "state", "read", "history", session=None)
    history_line = next(line for line in history.stdout.splitlines() if handoff in line)
    assert "[claimed]" in history_line
    assert "— Relay the task" in history_line
    assert "Handoff task" not in history_line


def test_history_uses_each_handoffs_own_title(workspace):
    result = run_ws(workspace, "state", "task", "new", "--title", "Shared task", session="session-a")
    task = task_id(result)
    fill_task(workspace, task)
    assert run_ws(workspace, "state", "task", "claim", task, session="session-a").ok

    handoffs: list[str] = []
    for title in ("First relay", "Second relay"):
        result = run_ws(
            workspace,
            "state",
            "handoff",
            "new",
            task,
            "--title",
            title,
            session="session-a",
        )
        assert result.ok, result.stderr
        handoff = result.stdout.strip().splitlines()[-1]
        fill_handoff(workspace, handoff)
        handoffs.append(handoff)

    for handoff in handoffs:
        assert run_ws(workspace, "state", "handoff", "claim", handoff, session="session-b").ok
    assert run_ws(workspace, "state", "fold", session=None).ok
    assert run_ws(workspace, "state", "check", session=None).ok

    history = run_ws(workspace, "state", "read", "history", session=None).stdout
    lines = [line for line in history.splitlines() if any(handoff in line for handoff in handoffs)]
    assert len(lines) == 2
    assert "— First relay" in lines[0]
    assert "— Second relay" in lines[1]
    assert "Shared task" not in "\n".join(lines)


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
    history = run_ws(workspace, "state", "read", "history", session=None).stdout
    dismissed_line = next(line for line in history.splitlines() if handoff in line)
    assert "[dismissed]" in dismissed_line
    assert "— Temporary relay" in dismissed_line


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
    assert "— Second relay" in current
