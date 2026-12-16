from tests.support import run_ws


def test_tmp_scratch_and_cache(workspace):
    result = run_ws(
        workspace,
        "tmp",
        "scratch",
        "new",
        "--title",
        "Probe",
        "--what",
        "a temporary probe",
        "--why",
        "test the scratch lifecycle",
        "--discard-when",
        "the probe is read",
        session=None,
    )
    assert result.ok, result.stderr
    scratch = result.stdout.strip().splitlines()[-1]
    assert scratch.startswith("SCR")
    assert run_ws(workspace, "tmp", "list", session=None).ok

    cache = workspace / "tmp" / "cache" / "probe"
    cache.mkdir(parents=True)
    (cache / "artifact.txt").write_text("cache\n", encoding="utf-8")
    assert run_ws(workspace, "tmp", "cache", "clean", "probe", session=None).ok
    assert not cache.exists()
    another = workspace / "tmp" / "cache" / "another"
    another.mkdir(parents=True)
    (another / "artifact.txt").write_text("cache\n", encoding="utf-8")
    assert run_ws(workspace, "tmp", "cache", "clean", "--all", session=None).ok
    assert not (workspace / "tmp" / "cache").exists()

    assert run_ws(workspace, "tmp", "scratch", "discard", scratch, session=None).ok
    assert run_ws(workspace, "tmp", "check", session=None).ok


def test_tmp_root_unknown_entry_names_the_managed_locations(workspace):
    (workspace / "tmp").mkdir(exist_ok=True)
    (workspace / "tmp" / "stray.txt").write_text("stray\n", encoding="utf-8")

    result = run_ws(workspace, "tmp", "check", session=None)

    assert result.returncode == 1
    assert "PLACE-1" in result.stdout
    assert "tmp scratch new" in result.stdout
    assert "tmp/cache/<tool>/" in result.stdout
