from pathlib import Path

from tests.support import enable, run_ws, tool_names


def _setup(workspace: Path) -> Path:
    enable(workspace, "handbook")
    result = run_ws(workspace, "handbook", "index", session=None)
    assert result.ok, result.stdout + result.stderr
    return workspace / ".agents" / "handbook"


def _new(workspace: Path, *args: str):
    return run_ws(workspace, "handbook", "new", *args, session=None)


def _first_page(handbook: Path) -> str:
    entries = handbook / "entries"
    return sorted(path.name for path in entries.iterdir() if path.is_dir())[0]


def _page(handbook: Path, page_id: str) -> Path:
    return handbook / "entries" / page_id / "page.md"


def test_handbook_is_absent_by_default(workspace):
    assert "handbook" not in tool_names(workspace)
    assert not (workspace / ".agents" / "handbook").exists()


def test_key_registers_a_page_in_catalog_and_routes(workspace):
    handbook = _setup(workspace)
    result = _new(
        workspace,
        "--title",
        "Git in this workspace",
        "--key",
        "git",
        "--when",
        "Before changing git state.",
    )
    assert result.ok, result.stdout + result.stderr
    page_id = _first_page(handbook)

    index = (handbook / "index.md").read_text(encoding="utf-8")
    routes = (handbook / "routes.md").read_text(encoding="utf-8")
    assert "Git in this workspace" in index
    assert page_id in index
    assert "`git`" in routes
    assert page_id in routes

    listed = run_ws(workspace, "handbook", "list", session=None)
    assert listed.ok, listed.stdout + listed.stderr
    assert "git" in listed.stdout
    assert page_id in listed.stdout

    checked = run_ws(workspace, "handbook", "check", session=None)
    assert checked.ok, checked.stdout
    aggregate = run_ws(workspace, "check", session=None)
    assert aggregate.ok, aggregate.stdout + aggregate.stderr


def test_unkeyed_page_lives_only_in_catalog(workspace):
    handbook = _setup(workspace)
    result = _new(workspace, "--title", "Personal reading notes")
    assert result.ok, result.stdout + result.stderr
    page_id = _first_page(handbook)

    index = (handbook / "index.md").read_text(encoding="utf-8")
    routes = (handbook / "routes.md").read_text(encoding="utf-8")
    assert page_id in index
    assert page_id not in routes


def test_archive_changes_status_without_moving_the_page(workspace):
    handbook = _setup(workspace)
    assert _new(
        workspace,
        "--title",
        "Git",
        "--key",
        "git",
        "--when",
        "Before git.",
    ).ok
    page_id = _first_page(handbook)
    page = _page(handbook, page_id)

    archived = run_ws(workspace, "handbook", "archive", page_id, session=None)
    assert archived.ok, archived.stdout + archived.stderr
    assert page.exists()
    assert "status: archived" in page.read_text(encoding="utf-8")
    routes = (handbook / "routes.md").read_text(encoding="utf-8")
    assert page_id not in routes
    assert "Archived" in (handbook / "index.md").read_text(encoding="utf-8")
    assert run_ws(workspace, "handbook", "check", session=None).ok

    restored = run_ws(workspace, "handbook", "restore", page_id, session=None)
    assert restored.ok, restored.stdout + restored.stderr
    assert "status: active" in page.read_text(encoding="utf-8")
    assert page_id in (handbook / "routes.md").read_text(encoding="utf-8")
    assert run_ws(workspace, "handbook", "check", session=None).ok


def test_duplicate_key_is_refused(workspace):
    _setup(workspace)
    first = _new(workspace, "--title", "One", "--key", "git", "--when", "Before git.")
    assert first.ok, first.stdout + first.stderr
    second = _new(workspace, "--title", "Two", "--key", "git", "--when", "Before git.")
    assert second.returncode != 0
    assert "already registered" in second.stderr


def test_invalid_status_is_rejected(workspace):
    handbook = _setup(workspace)
    assert _new(workspace, "--title", "Git").ok
    page = _page(handbook, _first_page(handbook))
    page.write_text(page.read_text(encoding="utf-8").replace("status: active", "status: stale"), encoding="utf-8")
    result = run_ws(workspace, "handbook", "check", session=None)
    assert result.returncode == 1
    assert "PAGE-3" in result.stdout


def test_missing_h1_is_rejected(workspace):
    handbook = _setup(workspace)
    assert _new(workspace, "--title", "Git").ok
    page = _page(handbook, _first_page(handbook))
    page.write_text(page.read_text(encoding="utf-8").replace("# Git", "Git"), encoding="utf-8")
    result = run_ws(workspace, "handbook", "check", session=None)
    assert result.returncode == 1
    assert "PAGE-7" in result.stdout


def test_generated_index_is_protected(workspace):
    handbook = _setup(workspace)
    assert _new(workspace, "--title", "Git").ok
    index = handbook / "index.md"
    index.write_text(index.read_text(encoding="utf-8") + "\nmanual\n", encoding="utf-8")
    result = run_ws(workspace, "handbook", "check", session=None)
    assert result.returncode == 1
    assert "INDEX-2" in result.stdout
