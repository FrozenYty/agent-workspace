from datetime import datetime, timezone
from pathlib import Path

from tests.support import create_identity, enable, fill_handoff, identity_id, run_ws


def _card_path(workspace: Path, role: str) -> Path:
    return workspace / ".agents" / "identity" / "roles" / f"{role}.md"


def _tenure_paths(workspace: Path) -> list[Path]:
    return sorted((workspace / ".agents" / "identity" / "tenures").glob("*.md"))


def _fields(path: Path) -> dict[str, str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    end = lines.index("---", 1)
    values: dict[str, str] = {}
    for line in lines[1:end]:
        key, sep, value = line.partition(":")
        assert sep
        values[key.strip()] = value.strip()
    return values


def _replace(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text, (path, old)
    path.write_text(text.replace(old, new, 1), encoding="utf-8", newline="\n")


FIELD_ORDER = (
    "id",
    "role",
    "event",
    "generation",
    "from",
    "to",
    "offer",
    "handoff",
    "written_by",
    "synthesis",
    "reason",
    "forced",
    "at",
)


def _write_event(path: Path, fields: dict[str, str]) -> None:
    lines = ["---", *(f"{key}: {fields[key]}" for key in FIELD_ORDER), "---", ""]
    lines.append(f"# Tenure — {fields['event']} — {fields['role']}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def _next_ten_id(workspace: Path) -> str:
    paths = _tenure_paths(workspace)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    stamps = sorted(path.stem[3:19] for path in paths)
    if stamps and stamp < stamps[-1]:
        stamp = stamps[-1]
    value = f"TEN{stamp}ZZZZ"
    assert value not in {path.stem for path in paths}
    return value


def _handoff(workspace: Path, session: str = "session-a", title: str = "Checks relay") -> str:
    created = run_ws(
        workspace, "state", "handoff", "new", "--title", title, session=session
    )
    assert created.ok, created.stderr
    handoff = created.stdout.strip().splitlines()[-1]
    fill_handoff(workspace, handoff)
    return handoff


def test_placeholder_card_refuses_assume_and_fails_check(workspace):
    enable(workspace, "identity")
    assert run_ws(workspace, "state", "fold", session=None).ok
    created = run_ws(workspace, "identity", "new", "--display", "Draft role", session=None)
    assert created.ok, created.stderr
    role = identity_id(created)
    assert role.startswith("PER")
    assumed = run_ws(workspace, "identity", "assume", role, session="session-a")
    assert assumed.returncode == 3
    assert "role card" in assumed.stderr
    assert _tenure_paths(workspace) == []

    checked = run_ws(workspace, "identity", "check", session=None)
    assert checked.returncode == 1
    assert "SHAPE-3" in checked.stdout
    assert "fill placeholder" in checked.stdout
    assert "identity check:" in checked.stdout
    assert checked.stderr == ""
    brief = run_ws(workspace, "identity", "brief", session="session-a")
    assert brief.ok
    assert "state: anonymous" in brief.stdout
    assert "Draft role" not in brief.stdout


def test_card_shape_and_legacy_entries_are_check_problems(workspace):
    role = create_identity(workspace)
    card = _card_path(workspace, role)
    original = card.read_text(encoding="utf-8")

    _replace(card, "project scope — the project lead", "project scope")
    bad = run_ws(workspace, "identity", "check", session=None)
    assert bad.returncode == 1
    assert "Leaves" in bad.stdout and "recipient" in bad.stdout
    card.write_text(original, encoding="utf-8", newline="\n")

    _replace(card, "kind: persona\n", "kind: persona\nholder: session-a\n")
    bad = run_ws(workspace, "identity", "check", session=None)
    assert bad.returncode == 1
    assert "SHAPE-1" in bad.stdout and "frontmatter" in bad.stdout
    card.write_text(original, encoding="utf-8", newline="\n")

    _replace(card, "# V.E.S.T.A.\n", "preface\n\n# V.E.S.T.A.\n")
    bad = run_ws(workspace, "identity", "check", session=None)
    assert bad.returncode == 1
    assert "first content" in bad.stdout
    card.write_text(original, encoding="utf-8", newline="\n")
    assert run_ws(workspace, "identity", "check", session=None).ok

    identity = workspace / ".agents" / "identity"
    for legacy in ("entries", "leases"):
        directory = identity / legacy
        directory.mkdir()
        bad = run_ws(workspace, "identity", "check", session=None)
        assert bad.returncode == 1
        assert "PLACE-1" in bad.stdout
        directory.rmdir()
    (identity / "notes.md").write_text("legacy notes\n", encoding="utf-8")
    bad = run_ws(workspace, "identity", "check", session=None)
    assert bad.returncode == 1
    assert "PLACE-1" in bad.stdout
    (identity / "notes.md").unlink()
    (identity / "roles" / "notes.txt").write_text("extra\n", encoding="utf-8")
    bad = run_ws(workspace, "identity", "check", session=None)
    assert bad.returncode == 1
    assert "PLACE-1" in bad.stdout
    (identity / "roles" / "notes.txt").unlink()
    assert run_ws(workspace, "identity", "check", session=None).ok


def test_card_purity_rejects_bold_gloss_tables_links_and_generated_lines(workspace):
    role = create_identity(workspace)
    card = _card_path(workspace, role)
    original = card.read_text(encoding="utf-8")
    cases = [
        (
            "# V.E.S.T.A.\n\n## Role",
            "# V.E.S.T.A.\n\n**Bold gloss**\n\n## Role",
            "italic gloss",
        ),
        (
            "The workspace steward.\n",
            "The workspace steward.\n\n  | a | b |\n",
            "table",
        ),
        (
            "The workspace steward.\n",
            "The workspace steward. [history](history.md)\n",
            "Markdown links",
        ),
        (
            "- I am the workspace steward.\n",
            "- I am the workspace steward.\nGenerated by identity fold at now; do not edit.\n",
            "generated content",
        ),
        (
            "The workspace steward.\n",
            "The workspace steward.\n\n### Extra heading\nTODO\n",
            "headings below H2",
        ),
    ]
    for old, new, expected in cases:
        _replace(card, old, new)
        bad = run_ws(workspace, "identity", "check", session=None)
        assert bad.returncode == 1, expected
        assert expected in bad.stdout
        card.write_text(original, encoding="utf-8", newline="\n")
    assert run_ws(workspace, "identity", "check", session=None).ok


def test_duplicate_frontmatter_keys_are_rejected(workspace):
    role = create_identity(workspace)
    card = _card_path(workspace, role)
    card_original = card.read_text(encoding="utf-8")
    _replace(card, "kind: persona\n", "kind: persona\nkind: persona\n")
    bad = run_ws(workspace, "identity", "check", session=None)
    assert bad.returncode == 1
    assert "PARSE-1" in bad.stdout and "duplicate frontmatter field" in bad.stdout
    card.write_text(card_original, encoding="utf-8", newline="\n")

    assert run_ws(workspace, "identity", "assume", role, session="session-a").ok
    assume_path = _tenure_paths(workspace)[0]
    original = assume_path.read_text(encoding="utf-8")
    _replace(assume_path, f"role: {role}\n", f"role: {role}\nrole: {role}\n")
    bad = run_ws(workspace, "identity", "check", session=None)
    assert bad.returncode == 1
    assert "PARSE-1" in bad.stdout and "duplicate frontmatter field" in bad.stdout
    assume_path.write_text(original, encoding="utf-8", newline="\n")
    assert run_ws(workspace, "identity", "check", session=None).ok


def test_tenure_shape_order_generation_and_view_problems(workspace):
    role = create_identity(workspace)
    assert run_ws(workspace, "identity", "assume", role, session="session-a").ok
    handoff = _handoff(workspace)
    assert run_ws(workspace, "identity", "offer", role, "--handoff", handoff, session="session-a").ok
    assume_path = _tenure_paths(workspace)[0]
    offer_path = _tenure_paths(workspace)[1]
    assume_original = assume_path.read_text(encoding="utf-8")
    offer_original = offer_path.read_text(encoding="utf-8")

    _replace(assume_path, "generation: 1\n", "generation: 2\n")
    bad = run_ws(workspace, "identity", "check", session=None)
    assert bad.returncode == 1
    assert "generation" in bad.stdout
    assume_path.write_text(assume_original, encoding="utf-8", newline="\n")

    assume_id = _fields(assume_path)["id"]
    _replace(
        assume_path,
        f"id: {assume_id}\nrole: {role}\n",
        f"role: {role}\nid: {assume_id}\n",
    )
    bad = run_ws(workspace, "identity", "check", session=None)
    assert bad.returncode == 1
    assert "canonical order" in bad.stdout
    assume_path.write_text(assume_original, encoding="utf-8", newline="\n")

    _replace(assume_path, "forced: false\n", "forced: maybe\n")
    bad = run_ws(workspace, "identity", "check", session=None)
    assert bad.returncode == 1
    assert "forced must be a boolean" in bad.stdout
    assume_path.write_text(assume_original, encoding="utf-8", newline="\n")

    at_value = _fields(assume_path)["at"]
    _replace(assume_path, f"at: {at_value}\n", "at: 2999-01-01T00:00:00+08:00\n")
    bad = run_ws(workspace, "identity", "check", session=None)
    assert bad.returncode == 1
    assert "at is in the future" in bad.stdout
    assume_path.write_text(assume_original, encoding="utf-8", newline="\n")

    _replace(offer_path, "handoff: " + handoff, "handoff: null")
    bad = run_ws(workspace, "identity", "check", session=None)
    assert bad.returncode == 1
    assert "offer needs a handoff" in bad.stdout
    offer_path.write_text(offer_original, encoding="utf-8", newline="\n")

    _replace(offer_path, "written_by: session-a", "written_by: session-b")
    bad = run_ws(workspace, "identity", "check", session=None)
    assert bad.returncode == 1
    assert "written_by must equal from" in bad.stdout
    offer_path.write_text(offer_original, encoding="utf-8", newline="\n")

    offer_path.write_text(
        offer_original.rstrip("\n") + "\nextra body line\n",
        encoding="utf-8",
        newline="\n",
    )
    bad = run_ws(workspace, "identity", "check", session=None)
    assert bad.returncode == 1
    assert "body must be the H1 only" in bad.stdout
    offer_path.write_text(offer_original, encoding="utf-8", newline="\n")

    assert run_ws(workspace, "identity", "check", session=None).ok
    assert run_ws(workspace, "identity", "fold", session=None).ok
    current_path = workspace / ".agents" / "identity" / "current.md"
    current_original = current_path.read_text(encoding="utf-8")
    current_path.write_text(current_original + "\nmanual line\n", encoding="utf-8", newline="\n")
    bad = run_ws(workspace, "identity", "check", session=None)
    assert bad.returncode == 1
    assert "GEN-1" in bad.stdout
    assert "does not match a fresh run" in bad.stdout
    current_path.write_text(current_original, encoding="utf-8", newline="\n")
    assert run_ws(workspace, "identity", "check", session=None).ok


def test_forged_double_offer_and_closed_offer_accept_fail_replay(workspace):
    role = create_identity(workspace)
    assert run_ws(workspace, "identity", "assume", role, session="session-a").ok
    handoff = _handoff(workspace)
    assert run_ws(workspace, "identity", "offer", role, "--handoff", handoff, session="session-a").ok
    offer_path = next(path for path in _tenure_paths(workspace) if _fields(path)["event"] == "offer")
    offer_fields = _fields(offer_path)

    double_id = _next_ten_id(workspace)
    double_path = offer_path.parent / f"{double_id}.md"
    _write_event(double_path, {**offer_fields, "id": double_id})
    bad = run_ws(workspace, "identity", "check", session=None)
    assert bad.returncode == 1
    assert "BEHAVE-1" in bad.stdout
    assert "offer requires an active role with no open offer" in bad.stdout
    double_path.unlink()

    assert run_ws(
        workspace, "identity", "withdraw", role, "--reason", "rethink", session="session-a"
    ).ok
    created = run_ws(
        workspace, "state", "handoff", "new", "--title", "Register B", session="session-b"
    )
    assert created.ok, created.stderr
    accept_id = _next_ten_id(workspace)
    accept_path = offer_path.parent / f"{accept_id}.md"
    _write_event(
        accept_path,
        {
            **offer_fields,
            "id": accept_id,
            "event": "accept",
            "to": "session-b",
            "offer": offer_fields["id"],
            "handoff": "null",
            "written_by": "session-b",
            "synthesis": "I accept the closed offer.",
        },
    )
    bad = run_ws(workspace, "identity", "check", session=None)
    assert bad.returncode == 1
    assert "BEHAVE-1" in bad.stdout
    assert "accept requires an open offer" in bad.stdout


def test_forged_session_binding_and_recover_shape_fail_check(workspace):
    first = create_identity(workspace, "First role")
    second = create_identity(workspace, "Second role")
    assert run_ws(workspace, "identity", "assume", first, session="session-a").ok
    assert run_ws(workspace, "identity", "assume", second, session="session-b").ok
    second_path = next(
        path for path in _tenure_paths(workspace) if _fields(path)["role"] == second
    )
    original = second_path.read_text(encoding="utf-8")
    _write_event(
        second_path,
        {**_fields(second_path), "to": "session-a", "written_by": "session-a"},
    )
    bad = run_ws(workspace, "identity", "check", session=None)
    assert bad.returncode == 1
    assert "BEHAVE-1" in bad.stdout
    assert "session session-a already holds a role" in bad.stdout
    second_path.write_text(original, encoding="utf-8", newline="\n")

    first_path = next(
        path for path in _tenure_paths(workspace) if _fields(path)["role"] == first
    )
    recover_id = _next_ten_id(workspace)
    recover_path = first_path.parent / f"{recover_id}.md"
    _write_event(
        recover_path,
        {
            "id": recover_id,
            "role": first,
            "event": "recover",
            "generation": "2",
            "from": "session-a",
            "to": "session-b",
            "offer": "null",
            "handoff": "null",
            "written_by": "session-b",
            "synthesis": "null",
            "reason": "owner asked",
            "forced": "false",
            "at": _fields(first_path)["at"],
        },
    )
    bad = run_ws(workspace, "identity", "check", session=None)
    assert bad.returncode == 1
    assert "SHAPE-2" in bad.stdout
    assert "recover forced must be true" in bad.stdout


def test_offer_handoff_cross_checks_are_aggregate_only(workspace):
    role = create_identity(workspace)
    assert run_ws(workspace, "identity", "assume", role, session="session-a").ok
    missing = "HND20261229T000000ZAAAA"
    offered = run_ws(
        workspace, "identity", "offer", role, "--handoff", missing, session="session-a"
    )
    assert offered.ok, offered.stderr
    assert run_ws(workspace, "identity", "check", session=None).ok
    checked = run_ws(workspace, "check", session=None)
    assert checked.returncode == 1
    assert "REF-2" in checked.stdout
    assert f"offer handoff {missing} does not exist" in checked.stdout

    other = "HND20261229T000001ZBBBB"
    wrong = run_ws(
        workspace, "identity", "offer", role, "--handoff", other, session="session-a"
    )
    assert wrong.returncode == 3


def test_offer_handoff_writer_must_match_the_offer_writer(workspace):
    role = create_identity(workspace)
    assert run_ws(workspace, "identity", "assume", role, session="session-a").ok
    handoff = _handoff(workspace, session="session-b", title="Someone else's handoff")
    offered = run_ws(
        workspace, "identity", "offer", role, "--handoff", handoff, session="session-a"
    )
    assert offered.ok, offered.stderr
    assert run_ws(workspace, "identity", "check", session=None).ok
    checked = run_ws(workspace, "check", session=None)
    assert checked.returncode == 1
    assert "REF-2" in checked.stdout
    assert f"offer handoff {handoff} was not written by session-a" in checked.stdout


def test_disabled_identity_area_is_ignored_by_aggregate_check(workspace):
    role = create_identity(workspace)
    assert run_ws(workspace, "identity", "assume", role, session="session-a").ok
    offered = run_ws(
        workspace,
        "identity",
        "offer",
        role,
        "--handoff",
        "HND20261229T000000ZAAAA",
        session="session-a",
    )
    assert offered.ok, offered.stderr
    checked = run_ws(workspace, "check", session=None)
    assert checked.returncode == 1

    config = workspace / "config.toml"
    text = config.read_text(encoding="utf-8")
    assert "[tools.identity]\nenabled = true" in text
    config.write_text(
        text.replace("[tools.identity]\nenabled = true", "[tools.identity]\nenabled = false", 1),
        encoding="utf-8",
        newline="\n",
    )
    assert run_ws(workspace, "check", session=None).ok
    assert run_ws(workspace, "identity", "check", session=None).returncode == 2
