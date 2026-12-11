from tests.support import run_ws


def test_tmp_index_creates_lowercase_index(workspace):
    result = run_ws(workspace, "tmp", "index", session=None)
    assert result.ok, result.stderr
    assert (workspace / "tmp" / "index.md").exists()
    result = run_ws(workspace, "tmp", "check", session=None)
    assert result.ok, result.stderr
