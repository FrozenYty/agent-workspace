from tests.support import create_identity, fill_handoff, run_ws


def _handoff(workspace, session="session-a"):
    created = run_ws(
        workspace,
        "state",
        "handoff",
        "new",
        "--title",
        "Role relay work",
        session=session,
    )
    assert created.ok, created.stderr
    handoff = created.stdout.strip().splitlines()[-1]
    fill_handoff(workspace, handoff)
    return handoff


def test_assume_offer_accept_and_brief_routing(workspace):
    role = create_identity(workspace)
    result = run_ws(workspace, "identity", "assume", role, session="session-a")
    assert result.ok, result.stderr
    tenure = result.stdout.strip()
    assert tenure.startswith("TEN")
    tenure_path = workspace / ".agents" / "identity" / "tenures" / f"{tenure}.md"
    assert tenure_path.is_file()
    assert "`session-a`" in (workspace / ".agents" / "sessions.md").read_text(encoding="utf-8")

    shown = run_ws(workspace, "identity", "show", role, session=None)
    assert shown.ok, shown.stderr
    assert "state: active" in shown.stdout
    assert "holder: session-a" in shown.stdout
    assert "history: identity history " + role in shown.stdout
    assert "# V.E.S.T.A." in shown.stdout

    holder_brief = run_ws(workspace, "identity", "brief", session="session-a")
    assert holder_brief.ok, holder_brief.stderr
    assert f"role: {role}" in holder_brief.stdout
    assert "state: active" in holder_brief.stdout
    assert "You are the current holder of this role." in holder_brief.stdout
    assert "## Voice" in holder_brief.stdout
    assert "# V.E.S.T.A." in holder_brief.stdout

    anonymous = run_ws(workspace, "identity", "brief", session="session-b")
    assert anonymous.ok, anonymous.stderr
    assert "role: none" in anonymous.stdout
    assert "state: anonymous" in anonymous.stdout
    assert "# V.E.S.T.A." not in anonymous.stdout

    handoff = _handoff(workspace, session="session-a")
    offered = run_ws(
        workspace,
        "identity",
        "offer",
        role,
        "--handoff",
        handoff,
        session="session-a",
    )
    assert offered.ok, offered.stderr
    assert offered.stdout.strip() == tenure
    shown = run_ws(workspace, "identity", "show", role, session=None)
    assert "state: offered" in shown.stdout
    assert f"open offer: from session-a, handoff {handoff}" in shown.stdout
    assert shown.stdout.count("tenure: TEN") == 1

    accepted = run_ws(
        workspace,
        "identity",
        "accept",
        role,
        "--synthesis",
        "I accept the stewardship and this handoff.",
        session="session-b",
    )
    assert accepted.ok, accepted.stderr
    assert accepted.stdout.strip() == tenure
    shown = run_ws(workspace, "identity", "show", role, session=None)
    assert "state: active" in shown.stdout
    assert "holder: session-b" in shown.stdout
    assert f"handoff: {handoff}" in shown.stdout

    new_brief = run_ws(workspace, "identity", "brief", session="session-b")
    assert new_brief.ok, new_brief.stderr
    assert f"handoff: {handoff}" in new_brief.stdout
    assert "# V.E.S.T.A." in new_brief.stdout
    old_brief = run_ws(workspace, "identity", "brief", session="session-a")
    assert "state: anonymous" in old_brief.stdout

    history = run_ws(workspace, "identity", "history", role, session=None)
    assert history.ok, history.stderr
    assert "assume" in history.stdout and "offer" in history.stdout and "accept" in history.stdout
    assert handoff in history.stdout
    assert "session-b" in history.stdout
    assert len(list((workspace / ".agents" / "identity" / "tenures").glob("*.md"))) == 1
    tenure_text = tenure_path.read_text(encoding="utf-8")
    assert "# Tenure\n" in tenure_text
    assert "[session-a] assume" in tenure_text
    assert f"[session-a] offer: {handoff}" in tenure_text
    assert "[session-b] accept: I accept the stewardship and this handoff." in tenure_text

    current = run_ws(workspace, "identity", "read", "current", session=None)
    assert current.ok, current.stderr
    assert "| Role | Persona | Holder | Tenure | Since |" in current.stdout
    assert "`session-b`" in current.stdout
    assert "## Open offers" not in current.stdout

    for command in (("identity", "check"), ("state", "check"), ("check",)):
        checked = run_ws(workspace, *command, session=None)
        assert checked.ok, checked.stdout + checked.stderr


def test_release_leaves_role_vacant_for_the_next_assume(workspace):
    role = create_identity(workspace)
    assumed = run_ws(workspace, "identity", "assume", role, session="session-a")
    assert assumed.ok, assumed.stderr
    tenure = assumed.stdout.strip()
    released = run_ws(
        workspace,
        "identity",
        "release",
        role,
        "--reason",
        "session ends without a successor",
        session="session-a",
    )
    assert released.ok, released.stderr
    assert released.stdout.strip() == tenure
    shown = run_ws(workspace, "identity", "show", role, session=None)
    assert "state: vacant" in shown.stdout
    assert "holder: none" in shown.stdout
    reassumed = run_ws(workspace, "identity", "assume", role, session="session-b")
    assert reassumed.ok, reassumed.stderr
    assert reassumed.stdout.strip() == tenure
    tenures = workspace / ".agents" / "identity" / "tenures"
    assert len(list(tenures.glob("*.md"))) == 1
    events = (tenures / f"{tenure}.md").read_text(encoding="utf-8")
    assert "[session-a] release: session ends without a successor" in events
    assert "[session-b] assume" in events
    assert "holder: session-b" in run_ws(workspace, "identity", "show", role, session=None).stdout


def test_session_moves_between_roles_across_separate_tenure_records(workspace):
    first = create_identity(workspace, "First role")
    second = create_identity(workspace, "Second role")

    assert run_ws(workspace, "identity", "assume", second, session="session-a").ok
    assert run_ws(
        workspace, "identity", "release", second, "--reason", "work finished", session="session-a"
    ).ok
    assert run_ws(workspace, "identity", "assume", first, session="session-a").ok
    checked = run_ws(workspace, "identity", "check", session=None)
    assert checked.ok, checked.stdout + checked.stderr
    assert "holder: session-a" in run_ws(workspace, "identity", "show", first, session=None).stdout
    assert "state: vacant" in run_ws(workspace, "identity", "show", second, session=None).stdout

    assert run_ws(
        workspace, "identity", "release", first, "--reason", "work finished", session="session-a"
    ).ok
    assert run_ws(workspace, "identity", "assume", second, session="session-a").ok
    checked = run_ws(workspace, "identity", "check", session=None)
    assert checked.ok, checked.stdout + checked.stderr
    assert "state: vacant" in run_ws(workspace, "identity", "show", first, session=None).stdout
    assert "holder: session-a" in run_ws(workspace, "identity", "show", second, session=None).stdout
    tenures = workspace / ".agents" / "identity" / "tenures"
    assert len(list(tenures.glob("*.md"))) == 2
