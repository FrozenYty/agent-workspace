import pytest

import lib


def test_folded_block_description():
    text = """---
name: test-skill
description: >-
  First line.
  Second line.
---

# Test
"""
    fields, body = lib.parse_markdown(text)
    assert fields["description"] == "First line. Second line."
    assert body.startswith("# Test")


def test_literal_block_description():
    text = """---
name: test-skill
description: |
  First line.
  Second line.
---

# Test
"""
    fields, _ = lib.parse_markdown(text)
    assert fields["description"] == "First line.\nSecond line.\n"


def test_single_quoted_description():
    text = """---
name: test-skill
description: 'A description: with a colon.'
---

# Test
"""
    fields, _ = lib.parse_markdown(text)
    assert fields["description"] == "A description: with a colon."


def test_missing_frontmatter_is_rejected():
    with pytest.raises(lib.UsageError, match="must start with"):
        lib.parse_markdown("# no frontmatter\n")


def test_missing_closing_marker_is_rejected():
    with pytest.raises(lib.UsageError, match="no closing"):
        lib.parse_markdown("---\nname: x\n")


def test_non_field_line_is_rejected():
    with pytest.raises(lib.UsageError, match="not a field"):
        lib.parse_markdown("---\nname: x\nnot a field\n---\n")


def test_duplicate_frontmatter_field_is_rejected():
    with pytest.raises(lib.UsageError, match="duplicate frontmatter field"):
        lib.parse_markdown("---\nname: x\nname: y\n---\n")


def test_null_and_empty_values_become_none():
    fields, _ = lib.parse_markdown("---\nparent:\nparallel: ~\nclear: null\n---\n")
    assert fields == {"parent": None, "parallel": None, "clear": None}


def test_render_markdown_round_trips():
    text = lib.render_markdown({"name": "x", "description": "d"}, "# Body\n")
    fields, body = lib.parse_markdown(text)
    assert fields == {"name": "x", "description": "d"}
    assert body == "# Body"
