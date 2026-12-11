from tests.support import enable, run_ws


def test_malformed_memory_entry_is_a_check_problem(workspace):
    enable(workspace, "memory")
    result = run_ws(workspace, "memory", "index", session=None)
    assert result.ok, result.stderr
    (workspace / ".agents" / "memory" / "entries" / "bad.md").write_text("# Broken\n", encoding="utf-8")
    result = run_ws(workspace, "memory", "check", session=None)
    assert result.returncode == 1
    assert "PARSE-1" in result.stdout
    assert result.stderr == ""
