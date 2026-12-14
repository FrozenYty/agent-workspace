import re

from tests.support import run_ws


def ledger_text(workspace):
    return (workspace / ".agents" / "sessions.md").read_text(encoding="utf-8")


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


def test_state_sessions_prints_the_workspace_ledger(workspace):
    result = run_ws(workspace, "state", "task", "new", "--title", "Ledger task", session="session-b")
    assert result.ok, result.stderr
    result = run_ws(workspace, "state", "sessions", session=None)
    assert result.ok, result.stderr
    assert "`session-b`" in result.stdout
