import re

from tests.support import fill_task, run_ws, task_id


def test_task_all_events_reach_a_done_record(workspace):
    result = run_ws(workspace, "state", "task", "new", "--title", "Task events", session="session-a")
    task = task_id(result)
    fill_task(workspace, task)

    assert run_ws(workspace, "state", "task", "claim", task, session="session-a").ok
    assert run_ws(workspace, "state", "task", "wait", task, "review", session="session-a").ok
    assert run_ws(workspace, "state", "task", "wake", task, session="session-a").ok
    assert run_ws(workspace, "state", "task", "adopt", task, "--reason", "take over", session="session-b").ok
    assert run_ws(workspace, "state", "task", "yield", task, session="session-b").ok
    assert run_ws(workspace, "state", "task", "claim", task, session="session-b").ok
    assert run_ws(workspace, "state", "task", "note", task, "a note", session="session-b").ok
    assert run_ws(workspace, "state", "task", "cancel", task, "--reason", "not needed", session="session-b").ok
    assert run_ws(workspace, "state", "task", "reopen", task, "--reason", "needed again", session="session-b").ok
    assert run_ws(workspace, "state", "task", "claim", task, session="session-b").ok
    assert run_ws(workspace, "state", "task", "finish", task, "--checked", "pytest -> passed", session="session-b").ok

    assert run_ws(workspace, "state", "fold", session=None).ok
    result = run_ws(workspace, "state", "check", session=None)
    assert result.ok, result.stderr
    record = (workspace / ".agents" / "state" / "entries" / f"{task}.md").read_text(encoding="utf-8")
    assert re.search(
        r"^- \d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2} \[session-a\] new$",
        record,
        re.MULTILINE,
    )
    history = run_ws(workspace, "state", "read", "history", session=None)
    assert task in history.stdout
    assert next(line for line in history.stdout.splitlines() if task in line).startswith("| done |")
