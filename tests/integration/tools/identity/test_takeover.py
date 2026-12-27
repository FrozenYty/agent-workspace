from tests.support import create_identity, fill_succession, run_ws


def test_takeover_and_release_guards(workspace):
    identity = create_identity(workspace)
    assert run_ws(workspace, "identity", "assume", identity, session="session-a").ok

    result = run_ws(workspace, "identity", "assume", identity, session="session-b")
    assert result.returncode == 3

    result = run_ws(
        workspace,
        "identity",
        "takeover",
        identity,
        "--reason",
        "previous holder stopped",
        session="session-b",
    )
    assert result.ok, result.stderr
    assert "active: session-b" in run_ws(workspace, "identity", "list", session=None).stdout
    shown = run_ws(workspace, "identity", "show", identity, session=None)
    assert shown.ok, shown.stderr
    assert "lease:             active (session-b)" in shown.stdout
    assert "latest succession: none" in shown.stdout

    result = run_ws(workspace, "identity", "release", identity, "--succession", "bad", session="session-a")
    assert result.returncode == 3
    result = run_ws(workspace, "identity", "release", identity, "--succession", "bad", session="session-b")
    assert result.returncode == 2
    assert run_ws(workspace, "identity", "check", session=None).ok


def test_succession_withdraw(workspace):
    identity = create_identity(workspace)
    assert run_ws(workspace, "identity", "assume", identity, session="session-a").ok
    result = run_ws(
        workspace,
        "state",
        "succession",
        "new",
        identity,
        "--title",
        "Withdraw relay",
        session="session-a",
    )
    assert result.ok, result.stderr
    succession = result.stdout.strip().splitlines()[-1]
    fill_succession(workspace, succession)
    result = run_ws(
        workspace,
        "state",
        "succession",
        "withdraw",
        succession,
        "--reason",
        "stay in this session",
        session="session-a",
    )
    assert result.ok, result.stderr
    assert run_ws(workspace, "state", "fold", session=None).ok
    assert run_ws(workspace, "state", "check", session=None).ok
    assert run_ws(workspace, "identity", "check", session=None).ok
