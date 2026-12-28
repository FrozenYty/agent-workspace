import json
from datetime import date, timedelta

from tests.support import enable, run_ws

MEMORY = (".agents", "memory")


def _reindex(workspace) -> None:
    assert run_ws(workspace, "memory", "index", session=None).ok


def _entry(
    workspace,
    name: str,
    body: str,
    *,
    kinds: str = "warning",
    primary_kind: str = "warning",
    triggers: str = "test | search",
) -> None:
    entries = workspace.joinpath(*MEMORY, "entries")
    entries.mkdir(parents=True, exist_ok=True)
    today = date.today().isoformat()
    text = "\n".join(
        [
            "---",
            f"kinds: {kinds}",
            f"primary_kind: {primary_kind}",
            "status: candidate",
            "source: agent",
            f"triggers: {triggers}",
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
    entries.joinpath(f"{name}.md").write_text(text, encoding="utf-8")


def _warning_body(extra: str = "", title: str = "Warning entry") -> str:
    return "\n".join(
        [
            f"**Prevents:** the wrong decision around {title}.",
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


def _concept_body() -> str:
    return "\n".join(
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


def _verify(workspace, name: str, session: str = "session-a") -> None:
    result = run_ws(workspace, "memory", "verify", name, session=session)
    assert result.ok, result.stdout + result.stderr


def _tick(recall_file, entry_name: str) -> None:
    lines = recall_file.read_text(encoding="utf-8").splitlines()
    updated = []
    for line in lines:
        if line.endswith(f" — {entry_name}") and line.startswith("- [ ] "):
            line = "- [x] " + line[len("- [ ] ") :]
        updated.append(line)
    recall_file.write_text("\n".join(updated) + "\n", encoding="utf-8")


def test_search_requires_session_and_empty_result_is_a_successful_no_match(workspace):
    enable(workspace, "memory")
    _reindex(workspace)
    _entry(workspace, "empty-entry", _warning_body(), triggers="known | search")
    _reindex(workspace)

    no_session = run_ws(workspace, "memory", "search", "known", session=None)
    assert no_session.returncode == 2
    assert no_session.stdout == ""
    assert "session_env" in no_session.stderr

    result = run_ws(workspace, "memory", "search", "no-such-word", session="session-a")
    assert result.ok, result.stdout + result.stderr
    assert result.stdout == "memory search: no matches\n"
    assert result.stderr == ""
    recall_file = workspace.joinpath(*MEMORY, "recalls", "session-a.md")
    assert not recall_file.exists()


def test_search_records_recall_checklist_and_check_reports_pending(workspace):
    enable(workspace, "memory")
    _reindex(workspace)
    _entry(workspace, "recall-one", _warning_body(), triggers="recall | search")
    _entry(workspace, "recall-two", _warning_body(), triggers="recall | search")
    _reindex(workspace)
    _verify(workspace, "recall-one")
    _verify(workspace, "recall-two")

    result = run_ws(workspace, "memory", "search", "recall", session="session-a")
    assert result.ok, result.stdout + result.stderr
    recall_file = workspace.joinpath(*MEMORY, "recalls", "session-a.md")
    assert recall_file.exists()
    text = recall_file.read_text(encoding="utf-8")
    assert text.startswith("# Recalls — session-a\n")
    today = date.today().isoformat()
    assert f"- [ ] {today} — recall-one" in text
    assert f"- [ ] {today} — recall-two" in text

    repeated = run_ws(workspace, "memory", "search", "recall", session="session-a")
    assert repeated.ok
    assert recall_file.read_text(encoding="utf-8") == text

    checked = run_ws(workspace, "memory", "check", session="session-a")
    assert checked.ok, checked.stdout + checked.stderr
    lines = checked.stdout.splitlines()
    assert "memory: recalled this session without a citation (2)" in checked.stdout
    assert "  - recall-one [warning]" in checked.stdout
    assert "  - recall-two [warning]" in checked.stdout
    assert lines[-2] == (
        "unverified this run: HIST-1 uses ledger append-only, HIST-2 entries not deleted or renamed "
        "(git history is the evidence)"
    )
    assert lines[-1] == "memory check: 0 problem(s)"
    assert lines.index("memory: recalled this session without a citation (2)") < len(lines) - 2
    aggregate = run_ws(workspace, "check", session="session-a")
    assert aggregate.ok, aggregate.stdout + aggregate.stderr
    assert "recalled this session without a citation" not in aggregate.stdout

    used = run_ws(
        workspace,
        "memory",
        "use",
        "recall-one",
        "--decision",
        "used the recalled entry",
        "--evidence",
        "pytest -> passed",
        session="session-a",
    )
    assert used.ok, used.stdout + used.stderr
    text = recall_file.read_text(encoding="utf-8")
    assert f"- [x] {today} — recall-one" in text
    assert f"- [ ] {today} — recall-two" in text

    checked = run_ws(workspace, "memory", "check", session="session-a")
    assert checked.ok, checked.stdout + checked.stderr
    assert "memory: recalled this session without a citation (1)" in checked.stdout
    assert "  - recall-one [warning]" not in checked.stdout
    assert "  - recall-two [warning]" in checked.stdout

    _tick(recall_file, "recall-two")
    checked = run_ws(workspace, "memory", "check", session="session-a")
    assert checked.ok, checked.stdout + checked.stderr
    assert "recalled this session without a citation" not in checked.stdout
    assert "  - recall-one [warning]" not in checked.stdout
    assert "  - recall-two [warning]" not in checked.stdout

    after = run_ws(workspace, "memory", "search", "recall", session="session-a")
    assert after.ok
    assert recall_file.read_text(encoding="utf-8").count("recall-one") == 1
    assert recall_file.read_text(encoding="utf-8").count("recall-two") == 1

    other_session = run_ws(workspace, "memory", "check", session="session-b")
    assert other_session.ok
    assert "recalled this session without a citation" not in other_session.stdout


def test_search_ticks_a_recall_already_cited_by_the_session(workspace):
    enable(workspace, "memory")
    _reindex(workspace)
    _entry(workspace, "pre-cited", _warning_body(), triggers="precited | search")
    _reindex(workspace)
    _verify(workspace, "pre-cited")
    assert run_ws(
        workspace,
        "memory",
        "use",
        "pre-cited",
        "--decision",
        "used before searching",
        "--evidence",
        "pytest -> passed",
        session="session-a",
    ).ok
    result = run_ws(workspace, "memory", "search", "precited", session="session-a")
    assert result.ok, result.stdout + result.stderr
    recall_file = workspace.joinpath(*MEMORY, "recalls", "session-a.md")
    assert "- [x] " in recall_file.read_text(encoding="utf-8")
    checked = run_ws(workspace, "memory", "check", session="session-a")
    assert checked.ok, checked.stdout + checked.stderr
    assert "recalled this session without a citation" not in checked.stdout


def test_use_is_unique_per_entry_session_and_normalized_decision(workspace):
    enable(workspace, "memory")
    _reindex(workspace)
    _entry(workspace, "use-key", _warning_body(), triggers="usekey | search")
    _entry(workspace, "use-key-two", _warning_body(), triggers="usekey | search")
    _reindex(workspace)
    _verify(workspace, "use-key")
    _verify(workspace, "use-key-two")

    def use(entry, decision, *, session="session-a", evidence="pytest -> passed"):
        return run_ws(
            workspace,
            "memory",
            "use",
            entry,
            "--decision",
            decision,
            "--evidence",
            evidence,
            session=session,
        )

    assert use("use-key", "  Choose   X  ").ok
    uses = workspace.joinpath(*MEMORY, "uses.md")
    assert "| Choose X |" in uses.read_text(encoding="utf-8")
    rows_before = uses.read_text(encoding="utf-8").count("| use-key |")

    for duplicate in ("Choose X", "choose x", "  CHOOSE\tX  "):
        result = use("use-key", duplicate)
        assert not result.ok
        assert "already cited" in result.stderr
    assert not use("use-key", "choose x", evidence="different evidence").ok
    assert uses.read_text(encoding="utf-8").count("| use-key |") == rows_before

    assert use("use-key", "Choose Y").ok
    assert use("use-key", "choose x", session="session-b").ok
    assert use("use-key-two", "choose x").ok
    assert uses.read_text(encoding="utf-8").count("| use-key |") == rows_before + 2

    checked = run_ws(workspace, "memory", "check", session=None)
    assert checked.ok, checked.stdout + checked.stderr


def test_duplicate_uses_rows_are_flagged_and_do_not_double_count(workspace):
    enable(workspace, "memory")
    _reindex(workspace)
    _entry(workspace, "duplicate-entry", _warning_body(), triggers="duptest | search")
    _reindex(workspace)
    _verify(workspace, "duplicate-entry")
    uses = workspace.joinpath(*MEMORY, "uses.md")
    uses.write_text(
        "\n".join(
            [
                "# Memory uses",
                "Append-only; one row per citation.",
                "",
                "| date | entry | session | decision | evidence |",
                "|---|---|---|---|---|",
                "| 2026-01-01 | duplicate-entry | session-a | Choose X | first |",
                "| 2026-01-02 | duplicate-entry | session-a | choose   x | second |",
                "",
            ]
        ),
        encoding="utf-8",
    )
    _reindex(workspace)
    checked = run_ws(workspace, "memory", "check", session=None)
    assert checked.returncode == 1
    assert "BEHAVE-3" in checked.stdout
    assert "first on line 6" in checked.stdout

    result = run_ws(workspace, "memory", "search", "duptest", session="session-a")
    assert result.ok, result.stdout + result.stderr
    assert "[cited 1]" in result.stdout


def test_search_orders_by_use_then_status_then_last_cited_then_name(workspace):
    enable(workspace, "memory")
    _reindex(workspace)
    for name in ("cited-old", "cited-new", "verified-zero", "candidate-zero", "retired-zero"):
        _entry(workspace, name, _warning_body(), triggers="ranktest | search")
    _reindex(workspace)
    for name in ("cited-old", "cited-new", "verified-zero"):
        _verify(workspace, name)
    assert run_ws(workspace, "memory", "retire", "retired-zero", "--reason", "history", session="session-a").ok

    uses = workspace.joinpath(*MEMORY, "uses.md")
    uses.write_text(
        "\n".join(
            [
                "# Memory uses",
                "Append-only; one row per citation.",
                "",
                "| date | entry | session | decision | evidence |",
                "|---|---|---|---|---|",
                "| 2026-01-01 | cited-old | session-a | old | e |",
                "| 2026-01-02 | cited-new | session-a | new | e |",
                "",
            ]
        ),
        encoding="utf-8",
    )
    _reindex(workspace)
    checked = run_ws(workspace, "memory", "check", session=None)
    assert checked.ok, checked.stdout + checked.stderr

    result = run_ws(workspace, "memory", "search", "ranktest", session="session-a")
    assert result.ok, result.stdout + result.stderr
    lines = result.stdout.splitlines()
    order = ["cited-new", "cited-old", "verified-zero", "candidate-zero", "retired-zero"]
    positions = [next(index for index, line in enumerate(lines) if line.startswith(name + " ")) for name in order]
    assert positions == sorted(positions)
    assert any("cited-new [warning] [cited 1] — " in line for line in lines)
    assert any("retired-zero [warning] [retired] [cited 0] — " in line for line in lines)
    pending = run_ws(workspace, "memory", "check", session="session-a")
    assert pending.ok, pending.stdout + pending.stderr
    assert "memory: recalled this session without a citation (1)" in pending.stdout
    assert "  - verified-zero [warning]" in pending.stdout
    assert "  - candidate-zero [warning]" not in pending.stdout
    assert "  - retired-zero [warning]" not in pending.stdout


def test_search_prefers_all_words_then_any_word_then_title(workspace):
    enable(workspace, "memory")
    _reindex(workspace)
    body = "\n".join(
        [
            "**Prevents:** picking the wrong matching line.",
            "",
            "## When it applies",
            "alpha only line",
            "",
            "## Symptoms",
            "alpha beta together line",
            "",
            "## Mechanism",
            "gamma only line",
            "",
            "## What to do",
            "Run the search.",
        ]
    )
    _entry(workspace, "line-entry", body, triggers="alpha | beta | gamma | delta | quarry")
    _reindex(workspace)

    all_words = run_ws(workspace, "memory", "search", "alpha", "beta", session="session-a")
    assert all_words.ok, all_words.stdout + all_words.stderr
    assert "alpha beta together line" in all_words.stdout
    assert "alpha only line" not in all_words.stdout

    any_word = run_ws(workspace, "memory", "search", "gamma", "delta", session="session-a")
    assert any_word.ok, any_word.stdout + any_word.stderr
    assert "gamma only line" in any_word.stdout

    title_fallback = run_ws(workspace, "memory", "search", "quarry", session="session-a")
    assert title_fallback.ok, title_fallback.stdout + title_fallback.stderr
    assert "— line-entry" in title_fallback.stdout


def test_search_shows_kinds_in_order_and_explicit_primary_kind(workspace):
    enable(workspace, "memory")
    _reindex(workspace)
    _entry(
        workspace,
        "kinds-order",
        _concept_body(),
        kinds="warning, concept",
        primary_kind="concept",
        triggers="kindsorder | search",
    )
    _reindex(workspace)
    checked = run_ws(workspace, "memory", "check", session=None)
    assert checked.ok, checked.stdout + checked.stderr
    _verify(workspace, "kinds-order")

    result = run_ws(workspace, "memory", "search", "kindsorder", session="session-a")
    assert result.ok, result.stdout + result.stderr
    assert "kinds-order [warning, concept] [cited 0] — kinds-order" in result.stdout


def test_recall_validation_reports_shape_and_reference_problems(workspace):
    enable(workspace, "memory")
    _reindex(workspace)
    _entry(workspace, "known-entry", _warning_body(), triggers="recalltest | search")
    _reindex(workspace)
    _verify(workspace, "known-entry")

    recall_dir = workspace.joinpath(*MEMORY, "recalls")
    recall_dir.mkdir(parents=True, exist_ok=True)
    today = date.today().isoformat()
    future = (date.today() + timedelta(days=1)).isoformat()
    recall_dir.joinpath("session-a.md").write_text(
        "\n".join(
            [
                "# Recalls — session-a",
                "",
                f"- [ ] {today} — missing-entry",
                f"- [x] {today} — known-entry",
                f"- [ ] {today} — known-entry",
                f"- [ ] {future} — known-entry",
                "- [ ] not a row",
                "",
            ]
        ),
        encoding="utf-8",
    )
    recall_dir.joinpath("session-unknown.md").write_text("# Recalls — session-unknown\n", encoding="utf-8")
    recall_dir.joinpath("session-bad-h1.md").write_text("# Wrong heading\n", encoding="utf-8")
    recall_dir.joinpath("notes.txt").write_text("not a recall file\n", encoding="utf-8")

    result = run_ws(workspace, "memory", "check", session=None)
    assert result.returncode == 1
    assert "REF-1" in result.stdout
    assert "missing-entry" in result.stdout
    assert "SHAPE-1" in result.stdout
    assert "repeats entry" in result.stdout
    assert "future" in result.stdout
    assert "not a valid recall row" in result.stdout
    assert "unknown session" in result.stdout
    assert "first line must be" in result.stdout
    assert "unknown file" in result.stdout

    aggregate = run_ws(workspace, "check", session=None)
    assert aggregate.returncode == 1
    assert "memory/recalls/" in aggregate.stdout


def test_use_rejects_blank_values_and_strict_uses_rows_are_checked(workspace):
    enable(workspace, "memory")
    _reindex(workspace)
    _entry(workspace, "use-entry", _warning_body(), triggers="usetest | search")
    _reindex(workspace)
    _verify(workspace, "use-entry")

    blank = run_ws(
        workspace,
        "memory",
        "use",
        "use-entry",
        "--decision",
        "   ",
        "--evidence",
        "pytest -> passed",
        session="session-a",
    )
    assert not blank.ok
    assert "non-empty" in blank.stderr
    assert not (workspace.joinpath(*MEMORY, "uses.md").read_text(encoding="utf-8").count("use-entry"))

    piped = run_ws(
        workspace,
        "memory",
        "use",
        "use-entry",
        "--decision",
        "a | b",
        "--evidence",
        "pytest -> passed",
        session="session-a",
    )
    assert not piped.ok
    assert "pipe" in piped.stderr

    multiline = run_ws(
        workspace,
        "memory",
        "use",
        "use-entry",
        "--decision",
        "choose it",
        "--evidence",
        "line one\nline two",
        session="session-a",
    )
    assert not multiline.ok
    assert "single line" in multiline.stderr

    valid = run_ws(
        workspace,
        "memory",
        "use",
        "use-entry",
        "--decision",
        "  choose it  ",
        "--evidence",
        "  pytest -> passed  ",
        session="session-a",
    )
    assert valid.ok, valid.stdout + valid.stderr
    uses = workspace.joinpath(*MEMORY, "uses.md")
    text = uses.read_text(encoding="utf-8")
    assert "| choose it | pytest -> passed |" in text

    today = date.today().isoformat()
    future = (date.today() + timedelta(days=1)).isoformat()
    uses.write_text(
        text
        + "\n".join(
            [
                f"| {today} | use-entry | session-a | d |  |",
                f"| {today} | use-entry | session-a | d | e | extra |",
                "| 2026-02-30 | use-entry | session-a | d | e |",
                f"| {future} | use-entry | session-a | d | e |",
                f"| {today} | use-entry | session-a | d | e |",
                "",
            ]
        ),
        encoding="utf-8",
    )
    checked = run_ws(workspace, "memory", "check", session=None)
    assert checked.returncode == 1
    assert "must have 5 cells" in checked.stdout
    assert "missing evidence" in checked.stdout
    assert "valid date" in checked.stdout
    assert "future" in checked.stdout


def test_use_refuses_a_structurally_invalid_entry(workspace):
    enable(workspace, "memory")
    _reindex(workspace)
    _entry(workspace, "use-structural", _warning_body(), triggers="usetest | search")
    _reindex(workspace)
    _verify(workspace, "use-structural")
    entry_path = workspace.joinpath(*MEMORY, "entries", "use-structural.md")
    entry_path.write_text(
        entry_path.read_text(encoding="utf-8").replace("**Prevents:**", "**No prevents:**"),
        encoding="utf-8",
    )
    result = run_ws(
        workspace,
        "memory",
        "use",
        "use-structural",
        "--decision",
        "choose it",
        "--evidence",
        "pytest -> passed",
        session="session-a",
    )
    assert not result.ok
    assert "Prevents" in result.stderr
    uses = workspace.joinpath(*MEMORY, "uses.md").read_text(encoding="utf-8")
    assert "use-structural" not in uses


def test_retired_view_orders_by_retired_on_then_rank_key(workspace):
    enable(workspace, "memory")
    _reindex(workspace)
    names = ["retired-a-new", "retired-b-new", "retired-c-old", "retired-d-old"]
    for name in names:
        _entry(workspace, name, _warning_body(), triggers="retiredtest | search")
    _reindex(workspace)
    for name in names:
        _verify(workspace, name)
    today = date.today()
    yesterday = (today - timedelta(days=1)).isoformat()
    uses = workspace.joinpath(*MEMORY, "uses.md")
    uses.write_text(
        "\n".join(
            [
                "# Memory uses",
                "Append-only; one row per citation.",
                "",
                "| date | entry | session | decision | evidence |",
                "|---|---|---|---|---|",
                "| 2026-01-01 | retired-d-old | session-a | d1 | e |",
                "| 2026-01-03 | retired-d-old | session-a | d2 | e |",
                "| 2026-01-02 | retired-c-old | session-a | d | e |",
                "",
            ]
        ),
        encoding="utf-8",
    )
    for name in names:
        assert run_ws(workspace, "memory", "retire", name, "--reason", "history", session="session-a").ok
    for name in ("retired-c-old", "retired-d-old"):
        path = workspace.joinpath(*MEMORY, "entries", f"{name}.md")
        path.write_text(
            path.read_text(encoding="utf-8").replace(
                f"retired_on: {today.isoformat()}", f"retired_on: {yesterday}"
            ),
            encoding="utf-8",
        )
    _reindex(workspace)
    checked = run_ws(workspace, "memory", "check", session=None)
    assert checked.ok, checked.stdout + checked.stderr
    retired = (workspace.joinpath(*MEMORY, "retired.md")).read_text(encoding="utf-8")
    assert "| Entry | Kinds | Retired on |" in retired
    lines = [line for line in retired.splitlines() if line.startswith("| `")]
    order = ["retired-a-new", "retired-b-new", "retired-d-old", "retired-c-old"]
    positions = [next(index for index, line in enumerate(lines) if line.startswith(f"| `{name}` |")) for name in order]
    assert positions == sorted(positions)
    assert next(line for line in lines if line.startswith("| `retired-a-new` |")).endswith(
        f"| {today.isoformat()} |"
    )
    assert next(line for line in lines if line.startswith("| `retired-d-old` |")).endswith(
        f"| {yesterday} |"
    )


def test_custom_kind_registers_and_spec_has_no_tag(workspace):
    enable(workspace, "memory")
    _reindex(workspace)
    kind_dir = workspace / "tools" / "memory" / "kinds" / "checklist"
    kind_dir.mkdir(parents=True)
    kind_dir.joinpath("kind.toml").write_text(
        "\n".join(
            [
                "schema = 2",
                'surface = "memory"',
                "surface_api = 1",
                "kind_contract = 1",
                'kind = "checklist"',
                "order = 50",
                'summary = "A reusable ordered checklist."',
                'description = "Steps with proof."',
                'use_when = "A procedure needs an explicit sequence."',
                'entry = "adapter.py"',
                "",
                'sections = ["Steps", "Proof"]',
                'evidence_sections = ["Proof"]',
                "",
            ]
        ),
        encoding="utf-8",
    )
    kind_dir.joinpath("adapter.py").write_text(
        "def validate(entry, engine):\n    return []\n", encoding="utf-8"
    )
    kind_dir.joinpath("README.md").write_text("# checklist — kind policy\n", encoding="utf-8")
    body = "\n".join(
        [
            "**Prevents:** skipping a required check.",
            "",
            "## Steps",
            "1. Run the check.",
            "",
            "## Proof",
            "The check ran.",
        ]
    )
    _entry(
        workspace,
        "custom-kind-entry",
        body,
        kinds="checklist",
        primary_kind="checklist",
        triggers="customkind | search",
    )
    _reindex(workspace)
    checked = run_ws(workspace, "memory", "check", session=None)
    assert checked.ok, checked.stdout + checked.stderr
    _verify(workspace, "custom-kind-entry")

    data = json.loads(run_ws(workspace, "spec", session=None).stdout)
    memory = next(tool for tool in data["tools"] if tool["name"] == "memory")
    assert any(item["kind"] == "checklist" for item in memory["kinds"])
    assert all("tag" not in item for item in memory["kinds"])
    search = next(command for command in memory["commands"] if command["path"] == ["search"])
    assert search["mutates"] is True
    assert search["requires_session"] is True
