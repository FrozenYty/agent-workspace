from pathlib import Path

from tests.support import run_ws


def _page(root: Path, relative: str, title: str, body: str) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"# {title}\n\n{body}", encoding="utf-8")
    if relative.startswith("docs/how-to/"):
        router = root / "docs" / "README.md"
        text = router.read_text(encoding="utf-8")
        if path.name not in text:
            router.write_text(
                text + f"\n- [test procedure](how-to/{path.name})\n",
                encoding="utf-8",
                newline="\n",
            )
    return path


def _check(workspace: Path):
    return run_ws(workspace, "check", session=None)


def test_unnumbered_how_to_headings_pass(workspace):
    _page(
        workspace,
        "docs/how-to/test-procedure.md",
        "Test a procedure",
        "## Before you start\n\nNothing.\n\n## Run the procedure\n\nDo the work.\n\n"
        "## Done when\n\nIt works.\n",
    )
    result = _check(workspace)
    assert result.ok, result.stdout + result.stderr


def test_numbered_how_to_heading_is_rejected(workspace):
    _page(
        workspace,
        "docs/how-to/test-procedure.md",
        "Test a procedure",
        "## 1. Run the procedure\n\nDo the work.\n",
    )
    result = _check(workspace)
    assert result.returncode != 0
    assert "SHAPE-5" in result.stdout


def test_numbered_reference_heading_is_allowed(workspace):
    _page(
        workspace,
        "docs/reference/test-page.md",
        "Test page",
        "## 1. A numbered reference section\n\nA stable fact.\n",
    )
    result = _check(workspace)
    assert result.ok, result.stdout + result.stderr
