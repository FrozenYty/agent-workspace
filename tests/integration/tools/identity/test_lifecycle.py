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
    assert result.stdout.strip().startswith("TEN")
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
    assert offered.stdout.strip().startswith("TEN")
    shown = run_ws(workspace, "identity", "show", role, session=None)
    assert "state: offered" in shown.stdout
    assert f"open offer: {offered.stdout.strip()} (from session-a, handoff {handoff})" in shown.stdout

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
    assert accepted.stdout.strip().startswith("TEN")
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
    assert run_ws(workspace, "identity", "assume", role, session="session-a").ok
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
    shown = run_ws(workspace, "identity", "show", role, session=None)
    assert "state: vacant" in shown.stdout
    assert "holder: none" in shown.stdout
    assert run_ws(workspace, "identity", "assume", role, session="session-b").ok
    assert "holder: session-b" in run_ws(workspace, "identity", "show", role, session=None).stdout
