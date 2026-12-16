import os
import re
import subprocess
import sys
import time

from tests.support import run_ws

ROW = re.compile(r"^\| `([^`]+)` \| (\S+) \|$")


def ledger_text(workspace):
    return (workspace / ".agents" / "sessions.md").read_text(encoding="utf-8")


def ledger_rows(workspace):
    rows = []
    for line in ledger_text(workspace).splitlines():
        match = ROW.match(line.strip())
        if match:
            rows.append((match.group(1), match.group(2)))
    return rows


def test_session_required_command_registers_the_session(workspace):
    result = run_ws(workspace, "state", "task", "new", "--title", "Ledger task", session="session-a")
    assert result.ok, result.stderr
    text = ledger_text(workspace)
    assert "`session-a`" in text
    assert "| session | first_seen |" in text
    assert re.search(r"\| `session-a` \| \d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2} \|", text)


def test_read_only_check_does_not_register_a_session(workspace):
    before = ledger_text(workspace)
    result = run_ws(workspace, "check", session="session-check")
    assert result.ok, result.stderr
    assert ledger_text(workspace) == before


def test_tmp_only_command_does_not_register_a_session(workspace):
    before = ledger_text(workspace)
    result = run_ws(
        workspace,
        "tmp",
        "scratch",
        "new",
        "--title",
        "Tmp only",
        "--what",
        "Disposable work",
        "--why",
        "Prove tmp does not register",
        "--discard-when",
        "Test ends",
        session="session-tmp",
    )
    assert result.ok, result.stderr
    assert ledger_text(workspace) == before


def test_session_rows_append_in_first_seen_order_not_session_id_order(workspace):
    first = run_ws(workspace, "state", "task", "new", "--title", "First", session="session-z")
    assert first.ok, first.stderr
    before = ledger_text(workspace)

    second = run_ws(workspace, "state", "task", "new", "--title", "Second", session="session-a")
    assert second.ok, second.stderr

    after = ledger_text(workspace)
    assert after.startswith(before)
    assert [session for session, _stamp in ledger_rows(workspace)] == ["session-z", "session-a"]


def test_registering_the_same_session_again_is_a_no_op(workspace):
    first = run_ws(workspace, "state", "task", "new", "--title", "First", session="session-a")
    assert first.ok, first.stderr
    before = ledger_text(workspace)

    second = run_ws(workspace, "state", "task", "new", "--title", "Second", session="session-a")
    assert second.ok, second.stderr

    assert ledger_text(workspace) == before


def test_check_rejects_an_out_of_order_registry(workspace):
    (workspace / ".agents" / "sessions.md").write_text(
        "\n".join(
            [
                "# Sessions",
                "Append-only, in first_seen order: one row per session on its first session-required command.",
                "",
                "| session | first_seen |",
                "|---|---|",
                "| `session-a` | 2026-12-14T00:27:11+08:00 |",
                "| `session-b` | 2026-12-13T23:44:35+08:00 |",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    result = run_ws(workspace, "check", session=None)

    assert result.returncode == 1
    assert "LEDGER-4" in result.stdout
    state_result = run_ws(workspace, "state", "check", session=None)
    assert state_result.ok, state_result.stdout + state_result.stderr


def test_check_rejects_duplicate_and_malformed_rows(workspace):
    (workspace / ".agents" / "sessions.md").write_text(
        "\n".join(
            [
                "# Sessions",
                "Append-only, in first_seen order: one row per session on its first session-required command.",
                "",
                "| session | first_seen |",
                "|---|---|",
                "| `session-a` | 2026-12-13T23:44:35+08:00 |",
                "| `session-a` | 2026-12-14T00:27:11+08:00 |",
                "| session-b | 2026-12-14T00:27:11+08:00 |",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    result = run_ws(workspace, "check", session=None)

    assert result.returncode == 1
    assert "LEDGER-1" in result.stdout
    assert "LEDGER-2" in result.stdout
    state_result = run_ws(workspace, "state", "check", session=None)
    assert state_result.ok, state_result.stdout + state_result.stderr


def test_registration_refuses_to_move_first_seen_backwards(workspace):
    before = "\n".join(
        [
            "# Sessions",
            "Append-only, in first_seen order: one row per session on its first session-required command.",
            "",
            "| session | first_seen |",
            "|---|---|",
            "| `session-future` | 2999-01-01T00:00:00+08:00 |",
        ]
    ) + "\n"
    (workspace / ".agents" / "sessions.md").write_text(before, encoding="utf-8")

    result = run_ws(workspace, "state", "task", "new", "--title", "Clock", session="session-now")

    assert not result.ok
    assert "first_seen would move backwards" in result.stderr
    assert ledger_text(workspace) == before


def test_registration_waits_for_the_session_lock(workspace):
    ready = workspace / "tmp" / "cache" / "kernel" / "lock-ready"
    release = workspace / "tmp" / "cache" / "kernel" / "lock-release"
    ready.parent.mkdir(parents=True, exist_ok=True)
    ready.unlink(missing_ok=True)
    release.unlink(missing_ok=True)
    holder_code = "\n".join(
        [
            "import sys, time",
            "from pathlib import Path",
            "sys.path.insert(0, str(Path('tools/host').resolve()))",
            "import host_core",
            "with host_core.Lock().exclusive(Path('tmp/cache/kernel/sessions.lock'), timeout=5.0):",
            "    Path('tmp/cache/kernel/lock-ready').write_text('ready', encoding='utf-8')",
            "    deadline = time.monotonic() + 5.0",
            "    while not Path('tmp/cache/kernel/lock-release').exists() and time.monotonic() < deadline:",
            "        time.sleep(0.02)",
        ]
    )
    holder = subprocess.Popen(
        [sys.executable, "-B", "-c", holder_code],
        cwd=workspace,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    )
    deadline = time.monotonic() + 5.0
    while not ready.exists() and time.monotonic() < deadline:
        assert holder.poll() is None, holder.stderr.read()
        time.sleep(0.02)
    assert ready.exists(), "lock holder did not become ready"

    child_env = dict(os.environ)
    child_env.update(
        {
            "PYTHONUTF8": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "WORKSPACE_SESSION_ID": "session-locked",
        }
    )
    registration = subprocess.Popen(
        [sys.executable, "-B", "tools/tools.py", "state", "task", "new", "--title", "Locked"],
        cwd=workspace,
        env=child_env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    )
    try:
        time.sleep(0.3)
        assert registration.poll() is None, "registration did not wait for the session lock"
        release.write_text("release", encoding="utf-8")
        stdout, stderr = registration.communicate(timeout=10)
        assert registration.returncode == 0, stderr
        assert "session-locked" in ledger_text(workspace)
    finally:
        if registration.poll() is None:
            registration.kill()
            registration.wait(timeout=5)
        if holder.poll() is None:
            release.write_text("release", encoding="utf-8")
            holder.wait(timeout=10)
        if holder.stderr is not None:
            holder.stderr.close()
