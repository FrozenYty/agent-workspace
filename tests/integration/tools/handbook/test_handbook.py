from pathlib import Path

import pytest

from tests.support import run_ws, tool_names


def _setup(workspace: Path) -> Path:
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


def _append(handbook: Path, page_id: str, text: str) -> None:
    page = _page(handbook, page_id)
    body = page.read_text(encoding="utf-8").rstrip("\n")
    page.write_text(body + "\n" + text + "\n", encoding="utf-8")


def test_handbook_is_required_and_empty_by_default(workspace):
    assert "handbook" in tool_names(workspace)
    assert not (workspace / ".agents" / "handbook").exists()
    listed = run_ws(workspace, "handbook", "list", session=None)
    assert listed.ok, listed.stdout + listed.stderr
    assert "routes: 0" in listed.stdout
    checked = run_ws(workspace, "handbook", "check", session=None)
    assert checked.ok, checked.stdout + checked.stderr
    assert "0 problem(s)" in checked.stdout
    aggregate = run_ws(workspace, "check", session=None)
    assert aggregate.ok, aggregate.stdout + aggregate.stderr
    assert not (workspace / ".agents" / "handbook").exists()


def test_indexed_empty_handbook_is_valid(workspace):
    handbook = _setup(workspace)
    assert (handbook / "entries").is_dir()
    assert not [path for path in (handbook / "entries").iterdir() if path.is_dir()]
    listed = run_ws(workspace, "handbook", "list", session=None)
    assert listed.ok, listed.stdout + listed.stderr
    assert "routes: 0" in listed.stdout
    assert run_ws(workspace, "handbook", "check", session=None).ok
    assert run_ws(workspace, "check", session=None).ok


def test_new_creates_the_area_and_views_without_a_prior_index(workspace):
    result = _new(
        workspace,
        "--title",
        "Reading notes",
        "--key",
        "reading",
        "--when",
        "Before recommending a reading.",
    )
    assert result.ok, result.stdout + result.stderr
    handbook = workspace / ".agents" / "handbook"
    page_id = _first_page(handbook)
    assert result.stdout == f"handbook: created .agents/handbook/entries/{page_id}\n"
    assert result.stderr == ""
    assert (handbook / "index.md").is_file()
    assert (handbook / "routes.md").is_file()
    assert run_ws(workspace, "handbook", "check", session=None).ok
    assert run_ws(workspace, "check", session=None).ok


def test_index_preserves_owner_pages_and_files(workspace):
    handbook = _setup(workspace)
    assert _new(
        workspace, "--title", "Git", "--key", "git", "--when", "Before git."
    ).ok
    page_id = _first_page(handbook)
    page_dir = handbook / "entries" / page_id
    (page_dir / "local.txt").write_text("owner reference\n", encoding="utf-8")
    _append(handbook, page_id, "See [the reference](local.txt).")
    before_page = _page(handbook, page_id).read_bytes()
    before_file = (page_dir / "local.txt").read_bytes()

    result = run_ws(workspace, "handbook", "index", session=None)
    assert result.ok, result.stdout + result.stderr
    assert result.stdout == "handbook: index written; 1 page(s)\n"
    assert result.stderr == ""
    assert _page(handbook, page_id).read_bytes() == before_page
    assert (page_dir / "local.txt").read_bytes() == before_file
    assert page_id in (handbook / "routes.md").read_text(encoding="utf-8")
    assert run_ws(workspace, "check", session=None).ok


def test_actions_report_handbook_prefixed_lines(workspace):
    handbook = _setup(workspace)
    created = _new(workspace, "--title", "Git", "--key", "git", "--when", "Before git.")
    page_id = _first_page(handbook)
    assert created.ok, created.stdout + created.stderr
    assert created.stdout == f"handbook: created .agents/handbook/entries/{page_id}\n"
    assert created.stderr == ""

    archived = run_ws(workspace, "handbook", "archive", page_id, session=None)
    assert archived.ok, archived.stdout + archived.stderr
    assert archived.stdout == f"handbook: archived {page_id}\n"
    assert archived.stderr == ""

    restored = run_ws(workspace, "handbook", "restore", page_id, session=None)
    assert restored.ok, restored.stdout + restored.stderr
    assert restored.stdout == f"handbook: restored {page_id}\n"
    assert restored.stderr == ""


def test_invalid_page_makes_list_and_index_report_findings_without_partial_output(workspace):
    handbook = _setup(workspace)
    assert _new(workspace, "--title", "Git", "--key", "git", "--when", "Before git.").ok
    page_id = _first_page(handbook)
    page = _page(handbook, page_id)
    index_path = handbook / "index.md"
    routes_path = handbook / "routes.md"
    before_index = index_path.read_bytes()
    before_routes = routes_path.read_bytes()
    page.write_text(
        page.read_text(encoding="utf-8").replace("status: active", "status: stale"),
        encoding="utf-8",
    )
    finding = f"{page_id}: PAGE-3 status must be active or archived"

    listed = run_ws(workspace, "handbook", "list", session=None)
    assert listed.returncode == 1
    assert listed.stderr == ""
    assert listed.stdout.splitlines() == [
        finding,
        "handbook list: 1 problem(s); nothing listed",
    ]
    assert "routes:" not in listed.stdout

    indexed = run_ws(workspace, "handbook", "index", session=None)
    assert indexed.returncode == 1
    assert indexed.stderr == ""
    assert indexed.stdout.splitlines() == [
        finding,
        "handbook index: 1 problem(s); nothing written",
    ]
    assert index_path.read_bytes() == before_index
    assert routes_path.read_bytes() == before_routes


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


def test_handbook_tables_include_page_paths_escape_cells_and_mark_empty_sections(workspace):
    handbook = _setup(workspace)
    empty_index = (handbook / "index.md").read_text(encoding="utf-8")
    empty_routes = (handbook / "routes.md").read_text(encoding="utf-8")
    assert "## Active\n\n- none yet" in empty_index
    assert "## Archived\n\n- none yet" in empty_index
    assert "| Key |" not in empty_routes
    assert "- none yet" in empty_routes
    assert "hand-edit" not in empty_index

    result = _new(
        workspace,
        "--title",
        "Pipe | page",
        "--key",
        "pipe-key",
        "--when",
        "Before a | pipe.",
    )
    assert result.ok, result.stdout + result.stderr
    page_id = _first_page(handbook)
    index = (handbook / "index.md").read_text(encoding="utf-8")
    routes = (handbook / "routes.md").read_text(encoding="utf-8")
    assert "Pipe \\| page" in index
    assert f"| `pipe-key` | `{page_id}` | `.agents/handbook/entries/{page_id}/page.md` | Before a \\| pipe. |" in routes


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


def test_archive_and_restore_preserve_page_bytes_except_status(workspace):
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
    raw = page.read_text(encoding="utf-8")
    raw = raw.replace(
        "status: active\nkey: git\nwhen: Before git.",
        "status: active\nwhen: Before git.\nkey: git",
        1,
    )
    page.write_text(raw + "\n\n  \n", encoding="utf-8", newline="\n")
    before = page.read_bytes()
    assert run_ws(workspace, "handbook", "check", session=None).ok

    assert run_ws(workspace, "handbook", "archive", page_id, session=None).ok
    after_archive = page.read_bytes()
    assert after_archive == before.replace(b"status: active", b"status: archived", 1)

    assert run_ws(workspace, "handbook", "restore", page_id, session=None).ok
    assert page.read_bytes() == before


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


def test_page_can_carry_a_user_file_that_it_links(workspace):
    handbook = _setup(workspace)
    assert _new(workspace, "--title", "Git", "--key", "git", "--when", "Before git.").ok
    page_id = _first_page(handbook)
    page_dir = handbook / "entries" / page_id
    (page_dir / "note.txt").write_text("evidence\n", encoding="utf-8")
    _append(handbook, page_id, "See [the note](note.txt).")

    checked = run_ws(workspace, "handbook", "check", session=None)
    assert checked.ok, checked.stdout
    assert run_ws(workspace, "check", session=None).ok


def test_missing_link_target_fails(workspace):
    handbook = _setup(workspace)
    assert _new(workspace, "--title", "Git").ok
    page_id = _first_page(handbook)
    _append(handbook, page_id, "See [missing](missing.txt).")

    result = run_ws(workspace, "handbook", "check", session=None)
    assert result.returncode == 1
    assert "LINK-2" in result.stdout


def test_link_escaping_handbook_fails(workspace):
    handbook = _setup(workspace)
    assert _new(workspace, "--title", "Git").ok
    page_id = _first_page(handbook)
    _append(handbook, page_id, "See [outside](../../../outside.txt).")

    result = run_ws(workspace, "handbook", "check", session=None)
    assert result.returncode == 1
    assert "LINK-1" in result.stdout


def test_directory_bundle_can_be_linked(workspace):
    handbook = _setup(workspace)
    assert _new(workspace, "--title", "Git").ok
    page_id = _first_page(handbook)
    bundle = handbook / "entries" / page_id / "repro"
    bundle.mkdir()
    (bundle / "args.json").write_text("{}\n", encoding="utf-8")
    _append(handbook, page_id, "See the [reproduction bundle](repro/).")

    checked = run_ws(workspace, "handbook", "check", session=None)
    assert checked.ok, checked.stdout


def test_symlink_inside_a_page_is_rejected(workspace):
    handbook = _setup(workspace)
    assert _new(workspace, "--title", "Git").ok
    page_id = _first_page(handbook)
    page_dir = handbook / "entries" / page_id
    target = page_dir / "note.txt"
    target.write_text("evidence\n", encoding="utf-8")
    link = page_dir / "note-link.txt"
    try:
        link.symlink_to(target)
    except OSError:
        pytest.skip("symlink creation is not permitted on this host")

    result = run_ws(workspace, "handbook", "check", session=None)
    assert result.returncode == 1
    assert "PAGE-8" in result.stdout


def test_routes_lists_active_routes_with_page_paths_and_triggers(workspace):
    handbook = _setup(workspace)
    assert _new(workspace, "--title", "Git", "--key", "git", "--when", "Before git.").ok
    page_id = _first_page(handbook)
    result = run_ws(workspace, "handbook", "routes", session=None)
    assert result.ok, result.stdout + result.stderr
    assert result.stdout == (
        f"git  {page_id}  .agents/handbook/entries/{page_id}/page.md\n"
        "  when: Before git.\n"
        "routes: 1\n"
    )
    assert (handbook / "routes.md").read_text(encoding="utf-8").count("| `git` |") == 1

    assert run_ws(workspace, "handbook", "archive", page_id, session=None).ok
    archived = run_ws(workspace, "handbook", "routes", session=None)
    assert archived.ok, archived.stdout + archived.stderr
    assert archived.stdout == "routes: 0\n"


def test_routes_on_an_empty_handbook_is_a_read_only_noop(workspace):
    result = run_ws(workspace, "handbook", "routes", session=None)
    assert result.ok, result.stdout + result.stderr
    assert result.stdout == "routes: 0\n"
    assert result.stderr == ""
    assert not (workspace / ".agents" / "handbook").exists()
    extra = run_ws(workspace, "handbook", "routes", "unexpected", session=None)
    assert extra.returncode == 2
    assert extra.stderr == "workspace: handbook routes: takes no arguments\n"


def test_routes_reports_page_problems_without_listing_partial_routes(workspace):
    handbook = _setup(workspace)
    assert _new(workspace, "--title", "Git", "--key", "git", "--when", "Before git.").ok
    page_id = _first_page(handbook)
    _page(handbook, page_id).write_text(
        _page(handbook, page_id).read_text(encoding="utf-8").replace("# Git", "Git"),
        encoding="utf-8",
    )
    result = run_ws(workspace, "handbook", "routes", session=None)
    assert result.returncode == 1
    assert "PAGE-7" in result.stdout
    assert "handbook routes: 1 problem(s); nothing listed" in result.stdout
    assert not result.stdout.endswith("routes: 1\n")
    assert not any(line.startswith("git  ") for line in result.stdout.splitlines())
