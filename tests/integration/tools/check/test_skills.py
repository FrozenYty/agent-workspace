from tests.support import run_ws

VALID = """---
name: {name}
description: A valid test skill.
---

# {title}

A valid skill for the contract test.

## When to use

- The test needs a skill.

## When not to use

- The test has no skill.

## Before you start

- The test has a workspace.

## Method

1. Create the skill.
2. Run the check.

## Done when

- The check exits 0.

## Failure modes

- The check is skipped → run it.
"""


def write_skill(workspace, name="test-skill", text=None, title="Test skill"):
    root = workspace / ".agents" / "skills" / name
    root.mkdir(parents=True)
    (root / "SKILL.md").write_text(text or VALID.format(name=name, title=title), encoding="utf-8")
    return root


def test_valid_skill_passes(workspace):
    write_skill(workspace)
    result = run_ws(workspace, "check", session=None)
    assert result.ok, result.stdout + result.stderr


def test_optional_frontmatter_fields_are_accepted(workspace):
    text = VALID.format(name="test-skill", title="Test skill").replace(
        "description: A valid test skill.",
        "description: A valid test skill.\nlicense: MIT",
    )
    write_skill(workspace, text=text)
    result = run_ws(workspace, "check", session=None)
    assert result.ok, result.stdout + result.stderr


def test_optional_rework_section_is_accepted(workspace):
    text = VALID.format(name="test-skill", title="Test skill").replace(
        "## Done when",
        "## Rework and escalation\n\n- Fix the defect locally.\n\n## Done when",
    )
    write_skill(workspace, text=text)
    result = run_ws(workspace, "check", session=None)
    assert result.ok, result.stdout + result.stderr


def test_rework_section_must_precede_done(workspace):
    text = VALID.format(name="test-skill", title="Test skill") + (
        "\n## Rework and escalation\n\n- Fix the defect locally.\n"
    )
    write_skill(workspace, text=text)
    result = run_ws(workspace, "check", session=None)
    assert result.returncode == 1
    assert "SKILL-11" in result.stdout


def test_unquoted_description_colon_is_rejected(workspace):
    text = VALID.format(name="test-skill", title="Test skill").replace(
        "description: A valid test skill.",
        "description: A valid test: it checks colon handling.",
    )
    write_skill(workspace, text=text)
    result = run_ws(workspace, "check", session=None)
    assert result.returncode == 1
    assert "SKILL-8" in result.stdout


def test_quoted_description_colon_is_accepted(workspace):
    text = VALID.format(name="test-skill", title="Test skill").replace(
        "description: A valid test skill.",
        'description: "A valid test: it checks colon handling."',
    )
    write_skill(workspace, text=text)
    result = run_ws(workspace, "check", session=None)
    assert result.ok, result.stdout + result.stderr


def test_missing_frontmatter_is_reported(workspace):
    write_skill(workspace, text="# Broken\n\n## When to use\n")
    result = run_ws(workspace, "check", session=None)
    assert result.returncode == 1
    assert "SKILL-5" in result.stdout


def test_missing_before_section_is_reported(workspace):
    text = VALID.format(name="test-skill", title="Test skill").replace(
        "## Before you start\n\n- The test has a workspace.\n\n",
        "",
    )
    write_skill(workspace, text=text)
    result = run_ws(workspace, "check", session=None)
    assert result.returncode == 1
    assert "Before you start" in result.stdout


def test_unknown_section_is_reported(workspace):
    write_skill(
        workspace,
        text=VALID.format(name="test-skill", title="Test skill").replace(
            "## Failure modes", "## Unknown section\n\n- no\n\n## Failure modes"
        ),
    )
    result = run_ws(workspace, "check", session=None)
    assert result.returncode == 1
    assert "SKILL-11" in result.stdout


def test_shared_resources_must_be_listed(workspace):
    root = write_skill(workspace)
    (root / "references").mkdir()
    (root / "references" / "notes.md").write_text("# Notes\n", encoding="utf-8")
    result = run_ws(workspace, "check", session=None)
    assert result.returncode == 1
    assert "SKILL-18" in result.stdout


def test_resources_must_use_a_table(workspace):
    root = write_skill(workspace)
    (root / "references").mkdir()
    (root / "references" / "notes.md").write_text("# Notes\n", encoding="utf-8")
    text = VALID.format(name="test-skill", title="Test skill") + (
        "\n## Resources\n\n- `references/notes.md` — reading notes.\n"
    )
    (root / "SKILL.md").write_text(text, encoding="utf-8")
    result = run_ws(workspace, "check", session=None)
    assert result.returncode == 1
    assert "SKILL-18" in result.stdout


def test_resources_must_stay_inside_the_skill(workspace):
    root = write_skill(workspace)
    (root / "references").mkdir()
    (root / "references" / "notes.md").write_text("# Notes\n", encoding="utf-8")
    text = VALID.format(name="test-skill", title="Test skill") + (
        "\n## Resources\n\n| Resource | Use when |\n|---|---|\n"
        "| `references/notes.md` | Reading notes. |\n"
    )
    (root / "SKILL.md").write_text(text, encoding="utf-8")
    result = run_ws(workspace, "check", session=None)
    assert result.ok, result.stdout + result.stderr


def test_resource_link_must_not_escape(workspace):
    root = write_skill(workspace)
    text = VALID.format(name="test-skill", title="Test skill") + "\nSee [outside](../../../README.md).\n"
    (root / "SKILL.md").write_text(text, encoding="utf-8")
    result = run_ws(workspace, "check", session=None)
    assert result.returncode == 1
    assert "SKILL-17" in result.stdout
