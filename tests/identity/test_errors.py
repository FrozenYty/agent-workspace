from tests.support import enable, run_ws


def test_malformed_card_is_a_check_problem(workspace):
    enable(workspace, "identity")
    entries = workspace / ".agents" / "identity" / "entries"
    entries.mkdir(parents=True)
    (entries / "PER20261210T000000ZAAAA.md").write_text("# Broken\n", encoding="utf-8")

    result = run_ws(workspace, "identity", "check", session=None)
    assert result.returncode == 1
    assert "PARSE-1" in result.stdout
    assert "identity check:" in result.stdout
    assert result.stderr == ""
