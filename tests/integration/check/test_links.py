from tests.support import run_ws


def test_missing_relative_link_is_reported(workspace):
    readme = workspace / "README.md"
    readme.write_text(
        readme.read_text(encoding="utf-8") + "\n[missing](docs/does-not-exist.md)\n",
        encoding="utf-8",
    )

    result = run_ws(workspace, "check", session=None)

    assert result.returncode == 1
    assert "LINK-2" in result.stdout
    assert "docs/does-not-exist.md" in result.stdout


def test_escaping_relative_link_is_reported(workspace):
    readme = workspace / "README.md"
    readme.write_text(
        readme.read_text(encoding="utf-8") + "\n[escape](../../outside.md)\n",
        encoding="utf-8",
    )

    result = run_ws(workspace, "check", session=None)

    assert result.returncode == 1
    assert "LINK-1" in result.stdout
    assert "../../outside.md" in result.stdout
