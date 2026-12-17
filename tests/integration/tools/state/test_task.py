import time

from tests.support import assert_view_line, fill_task, run_ws, task_id


def _new_task(workspace, title: str) -> str:
    result = run_ws(workspace, "state", "task", "new", "--title", title, session="session-a")
    task = task_id(result)
    fill_task(workspace, task)
    return task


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
    assert_view_line(next(line for line in result.stdout.splitlines() if task in line))


def test_task_current_orders_open_waiting_claimed(workspace):
    claimed = _new_task(workspace, "Claimed task")
    assert run_ws(workspace, "state", "task", "claim", claimed, session="session-a").ok
    waiting = _new_task(workspace, "Waiting task")
    assert run_ws(workspace, "state", "task", "claim", waiting, session="session-a").ok
    assert run_ws(workspace, "state", "task", "wait", waiting, "a dependency", session="session-a").ok
    open_task = _new_task(workspace, "Open task")

    result = run_ws(workspace, "state", "read", "current", session=None)
    assert result.ok, result.stderr
    lines = {
        task: next(line for line in result.stdout.splitlines() if task in line)
        for task in (claimed, waiting, open_task)
    }
    assert "[claimed]" in lines[claimed]
    assert "[waiting]" in lines[waiting]
    assert "[open]" in lines[open_task]
    for line in lines.values():
        assert_view_line(line)
    ids = [line.split("] ", 1)[1].split(" ", 1)[0] for line in result.stdout.splitlines() if line.startswith("- [")]
    assert ids.index(open_task) < ids.index(waiting) < ids.index(claimed)


def test_task_history_orders_by_resolution_time(workspace):
    first = _new_task(workspace, "First created")
    second = _new_task(workspace, "Second created")
    assert run_ws(workspace, "state", "task", "claim", first, session="session-a").ok
    assert run_ws(workspace, "state", "task", "claim", second, session="session-a").ok
    assert run_ws(
        workspace, "state", "task", "finish", second, "--checked", "pytest -> passed", session="session-a"
    ).ok
    time.sleep(1.05)
    assert run_ws(
        workspace, "state", "task", "finish", first, "--checked", "pytest -> passed", session="session-a"
    ).ok

    result = run_ws(workspace, "state", "read", "history", session=None)
    assert result.ok, result.stderr
    ids = [line.split("] ", 1)[1].split(" ", 1)[0] for line in result.stdout.splitlines() if line.startswith("- [")]
    assert ids.index(second) < ids.index(first)
