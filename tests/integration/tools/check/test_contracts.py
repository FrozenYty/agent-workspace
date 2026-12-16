from tests.support import run_ws


def test_workspace_check_passes(workspace):
    result = run_ws(workspace, "check", session=None)
    assert result.ok, result.stderr
    assert "0 problem(s)" in result.stdout


def test_check_keeps_the_repository_root_clean(workspace):
    before = {path.name for path in workspace.iterdir()}
    result = run_ws(workspace, "check", session=None)
    assert result.ok, result.stderr
    after = {path.name for path in workspace.iterdir()}
    assert before <= after
    assert after - before <= {"tmp"}
    assert not any(name.startswith(".host-check-") for name in after)

    cache = workspace / "tmp" / "cache" / "host"
    assert cache.is_dir()
    assert not list(cache.iterdir())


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
