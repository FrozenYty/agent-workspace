from datetime import date

from tests.support import enable, run_ws


def _reindex(workspace) -> None:
    assert run_ws(workspace, "memory", "index", session=None).ok


def _entry(
    root,
    name: str,
    body: str,
    *,
    kinds: str = "warning",
    primary_kind: str | None = None,
    source: str = "agent",
) -> None:
    entries = root / ".agents" / "memory" / "entries"
    entries.mkdir(parents=True, exist_ok=True)
    today = date.today().isoformat()
    text = "\n".join(
        [
            "---",
            f"kinds: {kinds}",
            f"primary_kind: {primary_kind or kinds.split(',')[0].strip()}",
            "status: candidate",
            f"source: {source}",
            "triggers: test | format",
            "verified_on: null",
            "verified_by: null",
            "retired_on: null",
            "retired_reason: null",
            "---",
            "",
            f"# {name} — {today}",
            "",
            body.strip(),
            "",
        ]
    )
    (entries / f"{name}.md").write_text(text, encoding="utf-8")


def _warning_body(extra: str = "") -> str:
    return "\n".join(
        [
            "**Prevents:** a silent failure.",
            "",
            "## When it applies",
            "When a warning is written.",
            "",
            "## Symptoms",
            "The check reports a problem.",
            "",
            "## Mechanism",
            "The guard never ran.",
            "",
            "## What to do",
            "Run the check and read the failure text.",
            extra,
        ]
    )


def test_structured_warning_passes_and_primary_kind_owns_sections(workspace):
    enable(workspace, "memory")
    assert run_ws(workspace, "memory", "index", session=None).ok
    _entry(workspace, "warning-entry", _warning_body(), kinds="warning, concept")
    _reindex(workspace)
    result = run_ws(workspace, "memory", "check", session=None)
    assert result.ok, result.stdout + result.stderr
    assert run_ws(workspace, "memory", "verify", "warning-entry", session="session-a").ok


def test_primary_kind_is_explicit_and_secondary_kinds_are_tags_only(workspace):
    enable(workspace, "memory")
    assert run_ws(workspace, "memory", "index", session=None).ok
    concept_body = "\n".join(
        [
            "**Prevents:** using an unverified concept as proof.",
            "",
            "## Mechanism",
            "The claim is explicit.",
            "",
            "## Examples",
            "An entry names its primary kind.",
            "",
            "## Failure modes",
            "The body follows the wrong kind.",
            "",
            "## Limits",
            "The kind contract is local.",
        ]
    )
    _entry(
        workspace,
        "concept-primary",
        concept_body,
        kinds="warning, concept",
        primary_kind="concept",
    )
    _reindex(workspace)
    result = run_ws(workspace, "memory", "check", session=None)
    assert result.ok, result.stdout + result.stderr
    assert run_ws(workspace, "memory", "verify", "concept-primary", session="session-a").ok

    _entry(workspace, "bad-primary", _warning_body(), kinds="warning", primary_kind="concept")
    _reindex(workspace)
    result = run_ws(workspace, "memory", "check", session=None)
    assert result.returncode == 1
    assert "must also be in kinds" in result.stdout
    (workspace / ".agents" / "memory" / "entries" / "bad-primary.md").unlink()

    _entry(workspace, "unknown-primary", _warning_body(), kinds="warning", primary_kind="no-such-kind")
    _reindex(workspace)
    result = run_ws(workspace, "memory", "check", session=None)
    assert result.returncode == 1
    assert "unknown primary_kind" in result.stdout
    (workspace / ".agents" / "memory" / "entries" / "unknown-primary.md").unlink()

    _entry(workspace, "unsorted-kinds", _warning_body(), kinds="concept, warning", primary_kind="warning")
    _reindex(workspace)
    result = run_ws(workspace, "memory", "check", session=None)
    assert result.returncode == 1
    assert "kinds must follow kind order" in result.stdout
    (workspace / ".agents" / "memory" / "entries" / "unsorted-kinds.md").unlink()

    _entry(workspace, "missing-primary", _warning_body(), kinds="warning", primary_kind="warning")
    path = workspace / ".agents" / "memory" / "entries" / "missing-primary.md"
    path.write_text(
        path.read_text(encoding="utf-8").replace("primary_kind: warning\n", ""),
        encoding="utf-8",
    )
    _reindex(workspace)
    result = run_ws(workspace, "memory", "check", session=None)
    assert result.returncode == 1
    assert "primary_kind is required" in result.stdout


def test_old_list_shape_is_rejected(workspace):
    enable(workspace, "memory")
    assert run_ws(workspace, "memory", "index", session=None).ok
    _entry(
        workspace,
        "old-shape",
        "\n".join(
            [
                "- **Prevents:** a silent regression.",
                "- **When:** an old shape is read.",
                "- **Why:** the old shape used one-line labels.",
                "- **Do:** migrate it.",
                "",
                "**Evidence:** pytest -> passed",
            ]
        ),
    )
    _reindex(workspace)
    result = run_ws(workspace, "memory", "check", session=None)
    assert result.returncode == 1
    assert "SHAPE-4" in result.stdout or "SHAPE-3" in result.stdout


def test_reserved_section_is_rejected(workspace):
    enable(workspace, "memory")
    assert run_ws(workspace, "memory", "index", session=None).ok
    body = _warning_body().replace("## Symptoms", "## Evidence")
    _entry(workspace, "reserved-section", body)
    _reindex(workspace)
    result = run_ws(workspace, "memory", "check", session=None)
    assert result.returncode == 1
    assert "reserved" in result.stdout or "SHAPE-4" in result.stdout


def test_precedent_needs_two_options(workspace):
    enable(workspace, "memory")
    assert run_ws(workspace, "memory", "index", session=None).ok
    body = "\n".join(
        [
            "**Prevents:** re-opening a settled decision.",
            "",
            "## Context",
            "A choice was required.",
            "",
            "## Options",
            "- Only one option was listed.",
            "",
            "## Decision",
            "Chose it.",
            "",
            "## Consequences",
            "It holds.",
            "",
            "## Revisit when",
            "The context changes.",
        ]
    )
    _entry(workspace, "one-option", body, kinds="precedent")
    _reindex(workspace)
    result = run_ws(workspace, "memory", "check", session=None)
    assert result.returncode == 1
    assert "OPTION-1" in result.stdout

    body = body.replace(
        "## Options\n- Only one option was listed.",
        "## Options\n- Option A was chosen.\n- Option B was rejected.",
    )
    (workspace / ".agents" / "memory" / "entries" / "one-option.md").unlink()
    _entry(workspace, "two-options", body, kinds="precedent")
    _reindex(workspace)
    result = run_ws(workspace, "memory", "check", session=None)
    assert result.ok, result.stdout + result.stderr


def test_inline_related_link_is_validated(workspace):
    enable(workspace, "memory")
    assert run_ws(workspace, "memory", "index", session=None).ok
    _entry(workspace, "other-warning", _warning_body())
    _entry(workspace, "linked-warning", _warning_body("See [the other warning](other-warning.md)."))
    _reindex(workspace)
    result = run_ws(workspace, "memory", "check", session=None)
    assert result.ok, result.stdout + result.stderr

    _entry(workspace, "broken-link", _warning_body("See [nothing](missing-entry.md)."))
    _reindex(workspace)
    result = run_ws(workspace, "memory", "check", session=None)
    assert result.returncode == 1
    assert "REF-2" in result.stdout


def test_source_user_checks_its_evidence_sections(workspace):
    enable(workspace, "memory")
    assert run_ws(workspace, "memory", "index", session=None).ok
    body = "\n".join(
        [
            "**Prevents:** choosing a cap for how tidy it reads.",
            "",
            "## Rule",
            "Prefer a power of two unless measured.",
            "",
            "## Scope",
            "Chosen size constants.",
            "",
            "## Why",
            'The owner said "prefer a power of two" (session-a).',
            "",
            "## Exceptions",
            "Measured values.",
        ]
    )
    _entry(workspace, "preference-entry", body, kinds="preference", source="user")
    _reindex(workspace)
    result = run_ws(workspace, "memory", "check", session=None)
    assert result.ok, result.stdout + result.stderr

    bad = body.replace('The owner said "prefer a power of two" (session-a).', "The owner prefers powers.")
    _entry(workspace, "preference-bad-source", bad, kinds="preference", source="user")
    _reindex(workspace)
    result = run_ws(workspace, "memory", "check", session=None)
    assert result.returncode == 1
    assert "SHAPE-3" in result.stdout
