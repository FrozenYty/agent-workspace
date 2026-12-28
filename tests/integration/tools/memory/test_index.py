from tests.support import enable, run_ws, write_memory_entry


def test_memory_index_creates_lowercase_views(workspace):
    enable(workspace, "memory")
    result = run_ws(workspace, "memory", "index", session=None)
    assert result.ok, result.stderr
    assert (workspace / ".agents" / "memory" / "index.md").exists()
    assert (workspace / ".agents" / "memory" / "retired.md").exists()
    assert (workspace / ".agents" / "memory" / "uses.md").exists()
    checked = run_ws(workspace, "memory", "check", session=None)
    assert checked.ok, checked.stdout + checked.stderr
    assert checked.stdout.splitlines()[-1] == "memory check: 0 problem(s)"


def test_memory_views_are_tables_and_skip_empty_tables(workspace):
    enable(workspace, "memory")
    assert run_ws(workspace, "memory", "index", session=None).ok
    empty_index = (workspace / ".agents" / "memory" / "index.md").read_text(encoding="utf-8")
    empty_retired = (workspace / ".agents" / "memory" / "retired.md").read_text(encoding="utf-8")
    assert "| Entry | Kinds |" not in empty_index
    assert "| Entry | Kinds | Retired on |" not in empty_retired
    assert "Legend:" in empty_index

    write_memory_entry(workspace, "table-entry", "A table entry")
    assert run_ws(workspace, "memory", "index", session=None).ok
    index = (workspace / ".agents" / "memory" / "index.md").read_text(encoding="utf-8")
    assert "| Entry | Kinds |" in index
    row = next(line for line in index.splitlines() if "table-entry" in line)
    assert row == "| `table-entry` | warning |"
