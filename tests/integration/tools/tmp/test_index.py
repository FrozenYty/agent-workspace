import re

from tests.support import run_ws


def test_tmp_index_creates_lowercase_index(workspace):
    created = run_ws(
        workspace,
        "tmp",
        "scratch",
        "new",
        "--title",
        "Index probe",
        "--what",
        "a row for the index",
        "--why",
        "prove the created column format",
        "--discard-when",
        "the index is read",
        session=None,
    )
    assert created.ok, created.stderr
    result = run_ws(workspace, "tmp", "index", session=None)
    assert result.ok, result.stderr
    assert (workspace / "tmp" / "index.md").exists()
    index = (workspace / "tmp" / "index.md").read_text(encoding="utf-8")
    assert re.search(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}", index)
    result = run_ws(workspace, "tmp", "check", session=None)
    assert result.ok, result.stderr
