from tests.support import fill_task, run_ws, task_id


def test_task_reaches_done_and_folds(workspace):
    result = run_ws(workspace, "state", "task", "new", "--title", "Task lifecycle", session="session-a")
    task = task_id(result)
    fill_task(workspace, task)

    result = run_ws(workspace, "state", "task", "claim", task, session="session-a")
    assert result.ok, result.stderr
    result = run_ws(
        workspace,
        "state",
        "task",
        "finish",
        task,
        "--checked",
        "pytest -> passed",
        session="session-a",
    )
    assert result.ok, result.stderr
    result = run_ws(workspace, "state", "fold", session=None)
    assert result.ok, result.stderr
    result = run_ws(workspace, "state", "check", session=None)
    assert result.ok, result.stderr

    result = run_ws(workspace, "state", "read", "history", session=None)
    assert result.ok, result.stderr
    assert task in result.stdout
    assert "[done]" in result.stdout
