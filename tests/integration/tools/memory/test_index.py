from tests.support import enable, run_ws


def test_memory_index_creates_lowercase_views(workspace):
    enable(workspace, "memory")
    result = run_ws(workspace, "memory", "index", session=None)
    assert result.ok, result.stderr
    assert (workspace / ".agents" / "memory" / "index.md").exists()
    assert (workspace / ".agents" / "memory" / "retired.md").exists()
    assert (workspace / ".agents" / "memory" / "uses.md").exists()
    checked = run_ws(workspace, "memory", "check", session=None)
    assert checked.ok, checked.stdout + checked.stderr
    assert checked.stdout.splitlines()[-1] == "memory check: 0 problem(s)"
