from pathlib import Path

from tests.support import run_ws


def _check(workspace: Path):
    return run_ws(workspace, "check", session=None)


def test_current_how_to_pages_are_all_named_in_the_router(workspace):
    router = (workspace / "docs" / "README.md").read_text(encoding="utf-8")
    for page in sorted((workspace / "docs" / "how-to").glob("*.md")):
        assert f"how-to/{page.name}" in router, f"{page.name} is missing from docs/README.md"


def test_an_unlinked_how_to_page_is_rejected(workspace):
    page = workspace / "docs" / "how-to" / "orphan-procedure.md"
    page.write_text("# Orphan procedure\n\n## Do it\n\nNothing.\n", encoding="utf-8")
    result = _check(workspace)
    assert result.returncode != 0
    assert "ROUTE-1" in result.stdout


def test_the_readme_must_link_the_docs_router(workspace):
    readme = workspace / "README.md"
    text = readme.read_text(encoding="utf-8")
    assert "docs/README.md" in text
    readme.write_text(
        text.replace("docs/README.md", "docs/"),
        encoding="utf-8",
        newline="\n",
    )
    result = _check(workspace)
    assert result.returncode != 0
    assert "ROUTE-2" in result.stdout


def test_agents_start_must_require_handbook_routes(workspace):
    agents = workspace / "AGENTS.md"
    text = agents.read_text(encoding="utf-8")
    assert ".agents/handbook/routes.md" in text
    agents.write_text(
        text.replace(".agents/handbook/routes.md", ".agents/handbook/"),
        encoding="utf-8",
        newline="\n",
    )
    result = _check(workspace)
    assert result.returncode != 0
    assert "ROUTE-3" in result.stdout
    assert ".agents/handbook/routes.md" in result.stdout


def test_agents_start_must_read_handbook_routes_before_acting(workspace):
    agents = workspace / "AGENTS.md"
    text = agents.read_text(encoding="utf-8")
    agents.write_text(
        text.replace(
            "3. Read `.agents/handbook/routes.md` when it exists",
            "3. Skip `.agents/handbook/routes.md` when it exists",
            1,
        ),
        encoding="utf-8",
        newline="\n",
    )
    result = _check(workspace)
    assert result.returncode != 0
    assert "ROUTE-3" in result.stdout
    assert "required step before acting" in result.stdout
