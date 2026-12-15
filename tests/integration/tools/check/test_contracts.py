from tests.support import run_ws


def test_workspace_check_passes(workspace):
    result = run_ws(workspace, "check", session=None)
    assert result.ok, result.stderr
    assert "0 problem(s)" in result.stdout


def test_stm_files_start_with_a_matrix_header(workspace):
    headers = [
        "tools/state/protocols/task/stm.md",
        "tools/state/protocols/handoff/stm.md",
        "tools/state/protocols/succession/stm.md",
        "tools/memory/stm.md",
        "tools/identity/stm.md",
        "tools/handbook/stm.md",
    ]
    for name in headers:
        assert (workspace / name).read_text(encoding="utf-8").startswith("# matrix: "), name
