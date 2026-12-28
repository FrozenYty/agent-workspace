import lib


def test_table_cell_is_one_line_and_escapes_pipes():
    assert lib.table_cell("  A | B\n C  ") == "A \\| B C"
    assert lib.table_cell("") == ""
    assert lib.table_cell(3) == "3"


def test_table_row_joins_pipe_safe_cells():
    assert lib.table_row("pending", "`HND1`", "A | B", "2026-01-01T00:00:00+08:00") == (
        "| pending | `HND1` | A \\| B | 2026-01-01T00:00:00+08:00 |"
    )


def test_table_cell_keeps_raw_backslashes_literal_before_pipes():
    raw = "A " + "\\" + "| B"
    escaped = lib.table_cell(raw)
    assert escaped == "A " + "\\" * 3 + "| B"
    assert lib.table_cell("A " + "\\\\" + "| B") == "A " + "\\" * 5 + "| B"


def test_table_markup_preserves_inline_escapes_and_only_pipe_escapes():
    link = lib.table_markup("[A \\\\| B](entry.md)")
    assert str(link) == "[A \\\\| B](entry.md)"
    assert lib.table_cell(link) == "[A " + "\\" * 3 + "| B](entry.md)"
    assert lib.table_row(link) == "| [A " + "\\" * 3 + "| B](entry.md) |"
