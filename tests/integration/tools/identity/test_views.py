import re

from tests.support import create_identity, enable, fill_handoff, run_ws


def test_identity_enablement_requires_no_persona(workspace):
    enable(workspace, "identity")
    assert run_ws(workspace, "state", "fold", session=None).ok
    fold = run_ws(workspace, "identity", "fold", session=None)
    assert fold.ok, fold.stderr
    assert (workspace / ".agents" / "identity" / "current.md").is_file()

    current = run_ws(workspace, "identity", "read", "current", session=None)
    assert current.ok
    assert "- Roles: 0" in current.stdout
    assert "- Active: 0" in current.stdout
    assert "- Open offers: 0" in current.stdout
    assert "- Vacant: 0" in current.stdout
    listed = run_ws(workspace, "identity", "list", session=None)
    assert listed.ok
    assert "identity: no roles" in listed.stdout
    brief = run_ws(workspace, "identity", "brief", session=None)
    assert brief.ok
    assert "role: none" in brief.stdout
    assert "state: no-session" in brief.stdout

    for command in (("state", "check"), ("identity", "check"), ("check",)):
        result = run_ws(workspace, *command, session=None)
        assert result.ok, result.stdout + result.stderr


def test_identity_views_and_show_route(workspace):
    role = create_identity(workspace)
    result = run_ws(workspace, "identity", "list", session=None)
    assert result.ok, result.stderr
    assert role in result.stdout
    assert "vacant" in result.stdout

    shown = run_ws(workspace, "identity", "show", role, session=None)
    assert shown.ok, shown.stderr
    assert shown.stderr == ""
    lines = shown.stdout.splitlines()
    assert lines[0] == f"role: {role}"
    assert lines[1] == "persona: V.E.S.T.A."
    assert "state: vacant" in lines
    assert "holder: none" in lines
    assert "history: identity history " + role in lines
    assert "# V.E.S.T.A." in shown.stdout
    assert "## Tenure" not in shown.stdout

    assert run_ws(workspace, "identity", "fold", session=None).ok
    current = run_ws(workspace, "identity", "read", "current", session=None).stdout
    assert "## Counts" in current
    assert "- Roles: 1" in current
    assert "- Vacant: 1" in current
    assert "All tenure events." in run_ws(
        workspace, "identity", "read", "history", "--all", session=None
    ).stdout
    assert "Window: last 1 days." in run_ws(
        workspace, "identity", "read", "history", "--days", "1", session=None
    ).stdout
    assert "no tenure events" in run_ws(workspace, "identity", "history", role, session=None).stdout
    listed = run_ws(workspace, "identity", "list", session=None).stdout
    assert re.search(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}", listed)
    assert not re.search(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}", listed)
    assert run_ws(workspace, "identity", "check", session=None).ok


def test_identity_views_are_tables_with_escaped_pipes_and_no_empty_tables(workspace):
    role = create_identity(workspace, "V | E")
    assert run_ws(workspace, "identity", "fold", session=None).ok
    empty_current = run_ws(workspace, "identity", "read", "current", session=None).stdout
    assert "| Role |" not in empty_current
    empty_history = run_ws(workspace, "identity", "read", "history", "--all", session=None).stdout
    assert "| Event |" not in empty_history

    assert run_ws(workspace, "identity", "assume", role, session="session-a").ok
    assert run_ws(workspace, "identity", "fold", session=None).ok
    current = run_ws(workspace, "identity", "read", "current", session=None).stdout
    assert "| Role | Persona | Holder | Tenure | Since |" in current
    current_row = next(line for line in current.splitlines() if role in line)
    assert "V \\| E" in current_row
    assert "`session-a`" in current_row

    history = run_ws(workspace, "identity", "read", "history", "--all", session=None).stdout
    assert "| Event | Tenure | Role | Persona | From → To | At |" in history
    history_row = next(line for line in history.splitlines() if line.startswith("| assume |"))
    assert "vacant → `session-a`" in history_row


def test_offer_and_accept_views(workspace):
    role = create_identity(workspace, "V.E.S.T.A.")
    assert run_ws(workspace, "identity", "assume", role, session="session-a").ok
    created = run_ws(
        workspace,
        "state",
        "handoff",
        "new",
        "--title",
        "View relay",
        session="session-a",
    )
    assert created.ok, created.stderr
    handoff = created.stdout.strip().splitlines()[-1]
    fill_handoff(workspace, handoff)
    offered = run_ws(
        workspace, "identity", "offer", role, "--handoff", handoff, session="session-a"
    )
    assert offered.ok, offered.stderr
    current = run_ws(workspace, "identity", "read", "current", session=None).stdout
    assert "## Open offers" in current
    assert f"`{handoff}`" in current
    assert "- Open offers: 1" in current
    assert run_ws(
        workspace,
        "identity",
        "accept",
        role,
        "--synthesis",
        "I accept the relay.",
        session="session-b",
    ).ok
    current = run_ws(workspace, "identity", "read", "current", session=None).stdout
    assert "## Open offers" not in current
    assert "`session-b`" in current
    history = run_ws(workspace, "identity", "read", "history", "--all", session=None).stdout
    assert "| accept |" in history
    assert "`session-a` → `session-b`" in history


def test_brief_routes_before_fold_and_while_offered(workspace):
    enable(workspace, "identity")
    no_session = run_ws(workspace, "identity", "brief", session=None)
    assert no_session.ok, no_session.stderr
    assert "role: none" in no_session.stdout
    assert "state: no-session" in no_session.stdout
    anonymous = run_ws(workspace, "identity", "brief", session="session-a")
    assert anonymous.ok, anonymous.stderr
    assert "state: anonymous" in anonymous.stdout
    assert "You are anonymous" in anonymous.stdout
    assert not (workspace / ".agents" / "identity").exists()

    role = create_identity(workspace, "V.E.S.T.A.")
    assert run_ws(workspace, "identity", "assume", role, session="session-a").ok
    created = run_ws(
        workspace, "state", "handoff", "new", "--title", "Brief relay", session="session-a"
    )
    assert created.ok, created.stderr
    handoff = created.stdout.strip().splitlines()[-1]
    fill_handoff(workspace, handoff)
    offered = run_ws(
        workspace, "identity", "offer", role, "--handoff", handoff, session="session-a"
    )
    assert offered.ok, offered.stderr
    tenure_id = offered.stdout.strip()

    holder = run_ws(workspace, "identity", "brief", session="session-a")
    assert holder.ok, holder.stderr
    assert "state: offered" in holder.stdout
    assert f"tenure: {tenure_id}" in holder.stdout
    assert f"open offer: from session-a, handoff {handoff}" in holder.stdout
    assert "# V.E.S.T.A." in holder.stdout
    assert "You are the current holder of this role." in holder.stdout
    assert f"Routes: identity show {role} · identity history {role}" in holder.stdout

    other = run_ws(workspace, "identity", "brief", session="session-b")
    assert other.ok, other.stderr
    assert "state: anonymous" in other.stdout
    assert f"active: {role}  V.E.S.T.A." in other.stdout
    assert f"open offer: {role}  V.E.S.T.A.  — session-a → pending" in other.stdout
    assert "# V.E.S.T.A." not in other.stdout

    unbound = run_ws(workspace, "identity", "brief", session=None)
    assert unbound.ok, unbound.stderr
    assert "state: no-session" in unbound.stdout
    assert f"active: {role}  V.E.S.T.A." in unbound.stdout
    assert "# V.E.S.T.A." not in unbound.stdout
