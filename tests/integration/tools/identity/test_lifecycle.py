from tests.support import enable, fill_card, fill_succession, identity_id, run_ws


def enabled_identity(workspace):
    enable(workspace, "identity")
    result = run_ws(workspace, "state", "fold", session=None)
    assert result.ok, result.stderr
    result = run_ws(workspace, "identity", "new", "--display", "V.E.S.T.A.", session=None)
    identity = identity_id(result)
    fill_card(workspace, identity)
    result = run_ws(workspace, "identity", "check", session=None)
    assert result.ok, result.stderr
    return identity


def test_identity_release_and_successor_assume(workspace):
    identity = enabled_identity(workspace)

    result = run_ws(workspace, "identity", "assume", identity, session="session-a")
    assert result.ok, result.stderr
    assert "`session-a`" in (workspace / ".agents" / "sessions.md").read_text(encoding="utf-8")
    shown = run_ws(workspace, "identity", "show", identity, session=None)
    assert shown.ok, shown.stderr
    assert "lease:             active (session-a)" in shown.stdout
    assert "latest succession: none" in shown.stdout

    result = run_ws(
        workspace,
        "state",
        "succession",
        "new",
        identity,
        "--title",
        "Identity relay",
        session="session-a",
    )
    assert result.ok, result.stderr
    succession = result.stdout.strip().splitlines()[-1]
    fill_succession(workspace, succession)

    result = run_ws(workspace, "identity", "release", identity, "--succession", succession, session="session-a")
    assert result.ok, result.stderr
    shown = run_ws(workspace, "identity", "show", identity, session=None)
    assert shown.ok, shown.stderr
    assert "lease:             dormant" in shown.stdout
    assert f"latest succession: {succession}" in shown.stdout

    result = run_ws(
        workspace,
        "state",
        "succession",
        "accept",
        succession,
        "--synthesis",
        "I understand the relay.",
        session="session-b",
    )
    assert result.ok, result.stderr

    result = run_ws(
        workspace,
        "identity",
        "assume",
        identity,
        "--succession",
        succession,
        session="session-b",
    )
    assert result.ok, result.stderr
    assert "`session-b`" in (workspace / ".agents" / "sessions.md").read_text(encoding="utf-8")
    shown = run_ws(workspace, "identity", "show", identity, session=None)
    assert shown.ok, shown.stderr
    assert "lease:             active (session-b)" in shown.stdout
    assert f"latest succession: {succession}" in shown.stdout

    result = run_ws(workspace, "state", "fold", session=None)
    assert result.ok, result.stderr
    history = run_ws(workspace, "identity", "read", "history", "--all", session=None)
    assert history.ok, history.stderr
    assert "dormant → `session-a`" in history.stdout
    assert "`session-a` → dormant" in history.stdout
    assert "dormant → `session-b`" in history.stdout
    assert "→ —" not in history.stdout
    assert run_ws(workspace, "identity", "check", session=None).ok
    assert run_ws(workspace, "state", "check", session=None).ok
    assert run_ws(workspace, "check", session=None).ok
