import time
from pathlib import Path

from tests.support import assert_view_line, fill_task, run_ws, task_id


def _new_task(workspace, title: str) -> str:
    result = run_ws(workspace, "state", "task", "new", "--title", title, session="session-a")
    task = task_id(result)
    fill_task(workspace, task)
    return task


def _fold_and_check(workspace) -> None:
    assert run_ws(workspace, "state", "fold", session=None).ok
    result = run_ws(workspace, "state", "check", session=None)
    assert result.ok, result.stdout + result.stderr
    assert result.stdout.splitlines()[-2:] == [
        "unverified this run: HIST-1 append-only, HIST-2 no deletion, HIST-3 no renaming "
        "(git history is the evidence)",
        "state check: 0 problem(s)",
    ]


def _task_text(workspace, task: str) -> tuple[Path, str]:
    path = workspace / ".agents" / "state" / "entries" / f"{task}.md"
    return path, path.read_text(encoding="utf-8")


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


def test_task_adopt_requires_another_holder_and_nonempty_reasons(workspace):
    task = _new_task(workspace, "Adoption rules")
    assert run_ws(workspace, "state", "task", "claim", task, session="session-a").ok

    self_adopt = run_ws(
        workspace, "state", "task", "adopt", task, "--reason", "taking over", session="session-a"
    )
    assert not self_adopt.ok
    assert "already holds" in self_adopt.stdout + self_adopt.stderr

    empty_adopt = run_ws(workspace, "state", "task", "adopt", task, "--reason", "", session="session-b")
    assert not empty_adopt.ok
    empty_cancel = run_ws(workspace, "state", "task", "cancel", task, "--reason", "", session="session-a")
    assert not empty_cancel.ok
    assert "must not be empty" in empty_cancel.stdout + empty_cancel.stderr

    assert run_ws(
        workspace, "state", "task", "finish", task, "--checked", "pytest -> passed", session="session-a"
    ).ok
    empty_reopen = run_ws(workspace, "state", "task", "reopen", task, "--reason", "", session="session-b")
    assert not empty_reopen.ok
    _fold_and_check(workspace)


def test_task_waiting_is_task_level_across_yield_and_adopt(workspace):
    task = _new_task(workspace, "Waiting across claims")
    assert run_ws(workspace, "state", "task", "claim", task, session="session-a").ok
    assert run_ws(workspace, "state", "task", "wait", task, "first blocker", session="session-a").ok
    assert run_ws(workspace, "state", "task", "wait", task, "second blocker", session="session-a").ok
    assert _task_text(workspace, task)[1].count("waiting_for: second blocker") == 1
    assert run_ws(workspace, "state", "task", "yield", task, session="session-a").ok
    assert run_ws(workspace, "state", "fold", session=None).ok
    current = run_ws(workspace, "state", "read", "current", session=None).stdout
    assert "[waiting]" in next(line for line in current.splitlines() if task in line)
    assert "claimed_by: null" in _task_text(workspace, task)[1]

    assert run_ws(workspace, "state", "task", "claim", task, session="session-b").ok
    assert run_ws(workspace, "state", "task", "adopt", task, "--reason", "take over", session="session-c").ok
    assert "waiting_for: second blocker" in _task_text(workspace, task)[1]
    assert run_ws(workspace, "state", "task", "wake", task, session="session-c").ok
    assert "waiting_for: null" in _task_text(workspace, task)[1]
    _fold_and_check(workspace)


def test_task_note_is_an_observation_by_any_session(workspace):
    task = _new_task(workspace, "Observed task")
    assert run_ws(workspace, "state", "task", "claim", task, session="session-a").ok
    assert run_ws(workspace, "state", "task", "yield", task, session="session-a").ok
    result = run_ws(workspace, "state", "task", "note", task, "session-b saw the task", session="session-b")
    assert result.ok, result.stderr
    text = _task_text(workspace, task)[1]
    assert "[session-b] note: session-b saw the task" in text
    assert "progress: open" in text
    _fold_and_check(workspace)


def test_task_checks_reject_empty_section_and_non_replayed_state(workspace):
    task = _new_task(workspace, "Shape rules")
    path, text = _task_text(workspace, task)
    path.write_text(text.replace("A test exercises the protocol.", "", 1), encoding="utf-8", newline="\n")
    result = run_ws(workspace, "state", "check", session=None)
    assert result.returncode == 1
    assert "must not be empty" in result.stdout
    assert result.stdout.splitlines()[-1] == "state check: 1 problem(s)"
    path.write_text(text, encoding="utf-8", newline="\n")

    assert run_ws(workspace, "state", "task", "claim", task, session="session-a").ok
    path, text = _task_text(workspace, task)
    path.write_text(text.replace("claimed_by: session-a", "claimed_by: null", 1), encoding="utf-8", newline="\n")
    result = run_ws(workspace, "state", "check", session=None)
    assert result.returncode == 1
    assert "claimed_by does not match the Events replay" in result.stdout


def test_task_replay_rejects_malformed_and_unknown_events(workspace):
    task = _new_task(workspace, "Event envelope")
    path, text = _task_text(workspace, task)
    path.write_text(
        text.replace(
            "<!-- generated by tools/state; do not edit -->",
            "<!-- generated by tools/state; do not edit -->\n- not an event",
            1,
        ),
        encoding="utf-8",
        newline="\n",
    )
    result = run_ws(workspace, "state", "check", session=None)
    assert result.returncode == 1
    assert "malformed event line" in result.stdout

    path.write_text(
        text.replace(
            "<!-- generated by tools/state; do not edit -->",
            "<!-- generated by tools/state; do not edit -->\n"
            "- 2026-12-17T15:00:00+08:00 [session-missing] bogus",
            1,
        ),
        encoding="utf-8",
        newline="\n",
    )
    result = run_ws(workspace, "state", "check", session=None)
    assert result.returncode == 1
    assert "unknown session" in result.stdout
    assert "unknown event" in result.stdout
    lines = result.stdout.splitlines()
    assert lines[-2] == (
        "unverified this run: HIST-1 append-only, HIST-2 no deletion, HIST-3 no renaming "
        "(git history is the evidence)"
    )
    assert lines[-1] == "state check: 4 problem(s)"


def test_task_terminal_time_is_a_validated_timestamp(workspace):
    task = _new_task(workspace, "Time rules")
    assert run_ws(workspace, "state", "task", "claim", task, session="session-a").ok
    assert run_ws(
        workspace, "state", "task", "finish", task, "--checked", "pytest -> passed", session="session-a"
    ).ok
    path, text = _task_text(workspace, task)
    assert run_ws(workspace, "state", "fold", session=None).ok
    assert run_ws(workspace, "state", "check", session=None).ok
    # Locate the actual terminal timestamp without assuming a value.
    resolved = next(line.split(": ", 1)[1] for line in text.splitlines() if line.startswith("resolved_at: "))
    path.write_text(
        text.replace(f"resolved_at: {resolved}", "resolved_at: 2026-01-01T00:00:00", 1),
        encoding="utf-8",
        newline="\n",
    )
    assert run_ws(workspace, "state", "fold", session=None).ok
    result = run_ws(workspace, "state", "check", session=None)
    assert result.returncode == 1
    assert "resolved_at is not a timestamp" in result.stdout

    path.write_text(
        text.replace(f"resolved_at: {resolved}", "resolved_at: null", 1),
        encoding="utf-8",
        newline="\n",
    )
    assert run_ws(workspace, "state", "fold", session=None).ok
    result = run_ws(workspace, "state", "check", session=None)
    assert result.returncode == 1
    assert "a terminal record needs resolved_at" in result.stdout
