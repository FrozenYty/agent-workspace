from tests.support import run_ws


def test_malformed_state_record_is_a_check_problem(workspace):
    result = run_ws(workspace, "state", "fold", session=None)
    assert result.ok, result.stderr
    entries = workspace / ".agents" / "state" / "entries"
    entries.mkdir(parents=True, exist_ok=True)
    (entries / "bad.md").write_text("# Broken\n", encoding="utf-8")
    result = run_ws(workspace, "state", "check", session=None)
    assert result.returncode == 1
    assert "PARSE-1" in result.stdout
    assert result.stderr == ""
    lines = result.stdout.splitlines()
    assert lines[-2] == (
        "unverified this run: HIST-1 append-only, HIST-2 no deletion, HIST-3 no renaming "
        "(git history is the evidence)"
    )
    assert lines[-1] == "state check: 1 problem(s)"
