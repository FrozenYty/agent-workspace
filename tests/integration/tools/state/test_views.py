from tests.support import run_ws


def test_state_counts_render_one_per_line(workspace):
    result = run_ws(workspace, "state", "read", session=None)
    assert result.ok, result.stdout + result.stderr
    assert "- Tasks: 0" in result.stdout
    assert "- Handoffs: 0" in result.stdout
    assert "\nTasks 0\n" not in result.stdout
