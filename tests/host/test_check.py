from tests.support import run_ws


def test_host_check_passes(workspace):
    result = run_ws(workspace, "host", "check", session="session-host")
    assert result.ok, result.stderr
    assert "0 problem(s), 0 warning(s)" in result.stdout
