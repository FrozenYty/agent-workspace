from tests.support import run_ws


def test_host_check_passes(workspace):
    result = run_ws(workspace, "host", "check", session="session-host")
    assert result.ok, result.stderr
    assert "0 problem(s), 0 warning(s)" in result.stdout


def test_host_check_probes_in_its_cache_and_leaves_the_root_clean(workspace):
    before = {path.name for path in workspace.iterdir()}
    result = run_ws(workspace, "host", "check", session="session-host")
    assert result.ok, result.stderr
    after = {path.name for path in workspace.iterdir()}
    assert before <= after
    assert after - before <= {"tmp"}
    assert not any(name.startswith(".host-check-") for name in after)

    cache = workspace / "tmp" / "cache" / "host"
    assert cache.is_dir()
    assert not list(cache.iterdir())

    listing = run_ws(workspace, "tmp", "list", session=None)
    assert listing.ok, listing.stderr
    assert "host" in listing.stdout
