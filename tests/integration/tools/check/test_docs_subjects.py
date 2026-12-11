from pathlib import Path

from tests.support import run_ws


def _page(root: Path, relative: str, title: str) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"# {title}\n\nA test page.\n", encoding="utf-8")
    return path


def _check(workspace: Path):
    return run_ws(workspace, "check", session=None)


def test_a_grouped_subject_with_two_pages_passes(workspace):
    _page(workspace, "docs/reference/test-subject/one.md", "One")
    _page(workspace, "docs/reference/test-subject/two.md", "Two")
    result = _check(workspace)
    assert result.ok, result.stdout + result.stderr


def test_a_subject_with_one_page_is_rejected(workspace):
    _page(workspace, "docs/reference/test-subject/one.md", "One")
    result = _check(workspace)
    assert result.returncode != 0
    assert "SUBJ-2" in result.stdout


def test_a_subject_cannot_have_a_readme(workspace):
    _page(workspace, "docs/reference/test-subject/one.md", "One")
    _page(workspace, "docs/reference/test-subject/README.md", "Readme")
    result = _check(workspace)
    assert result.returncode != 0
    assert "SUBJ-3" in result.stdout


def test_a_subject_cannot_have_child_directories(workspace):
    _page(workspace, "docs/reference/test-subject/one.md", "One")
    _page(workspace, "docs/reference/test-subject/two.md", "Two")
    (workspace / "docs/reference/test-subject/nested").mkdir()
    result = _check(workspace)
    assert result.returncode != 0
    assert "SUBJ-4" in result.stdout


def test_a_nested_subject_page_is_rejected(workspace):
    _page(workspace, "docs/reference/test-subject/nested/one.md", "One")
    result = _check(workspace)
    assert result.returncode != 0
    assert "SUBJ-6" in result.stdout


def test_a_subject_name_is_lowercase_hyphenated(workspace):
    _page(workspace, "docs/reference/Bad_Name/one.md", "One")
    _page(workspace, "docs/reference/Bad_Name/two.md", "Two")
    result = _check(workspace)
    assert result.returncode != 0
    assert "SUBJ-5" in result.stdout


def test_decisions_does_not_have_subject_directories(workspace):
    _page(workspace, "docs/decisions/test-subject/one.md", "One")
    result = _check(workspace)
    assert result.returncode != 0
    assert "SUBJ-1" in result.stdout
