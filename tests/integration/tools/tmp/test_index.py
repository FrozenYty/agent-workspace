import re

from tests.support import run_ws


def test_tmp_index_creates_lowercase_index(workspace):
    first = run_ws(
        workspace,
        "tmp",
        "scratch",
        "new",
        "--title",
        "First probe",
        "--what",
        "the first row",
        "--why",
        "prove newest-first ordering",
        "--discard-when",
        "the index is read",
        session=None,
    )
    assert first.ok, first.stderr
    first_id = first.stdout.strip().splitlines()[-1]
    created = run_ws(
        workspace,
        "tmp",
        "scratch",
        "new",
        "--title",
        "Second probe",
        "--what",
        "a row for the index",
        "--why",
        "prove the created column format",
        "--discard-when",
        "the index is read",
        session=None,
    )
    assert created.ok, created.stderr
    second_id = created.stdout.strip().splitlines()[-1]
    result = run_ws(workspace, "tmp", "index", session=None)
    assert result.ok, result.stderr
    assert (workspace / "tmp" / "index.md").exists()
    index = (workspace / "tmp" / "index.md").read_text(encoding="utf-8")
    assert re.search(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}", index)
    assert index.index(second_id) < index.index(first_id)
    result = run_ws(workspace, "tmp", "check", session=None)
    assert result.ok, result.stderr
