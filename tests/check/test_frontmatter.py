from tools import lib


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
