from tests.support import create_identity, fill_handoff, run_ws


def test_recover_guards_and_forced_replacement(workspace):
    role = create_identity(workspace)
    assert run_ws(workspace, "identity", "assume", role, session="session-a").ok
    refused = run_ws(workspace, "identity", "assume", role, session="session-b")
    assert refused.returncode == 3
    refused = run_ws(
        workspace,
        "identity",
        "recover",
        role,
        "--reason",
        "previous holder stopped responding",
        session="session-a",
    )
    assert refused.returncode == 3
    recovered = run_ws(
        workspace,
        "identity",
        "recover",
        role,
        "--reason",
        "previous holder stopped responding",
        session="session-b",
    )
    assert recovered.ok, recovered.stderr
    assert recovered.stdout.strip().startswith("TEN")
    shown = run_ws(workspace, "identity", "show", role, session=None)
    assert "holder: session-b" in shown.stdout
    history = run_ws(workspace, "identity", "history", role, session=None).stdout
    assert "recover" in history and "forced=true" in history
    assert run_ws(workspace, "identity", "check", session=None).ok


def test_offer_withdraw_and_guards(workspace):
    role = create_identity(workspace)
    assert run_ws(workspace, "identity", "assume", role, session="session-a").ok
    handoff_created = run_ws(
        workspace,
        "state",
        "handoff",
        "new",
        "--title",
        "Withdraw relay",
        session="session-a",
    )
    assert handoff_created.ok, handoff_created.stderr
    handoff = handoff_created.stdout.strip().splitlines()[-1]
    fill_handoff(workspace, handoff)

    refused = run_ws(
        workspace,
        "identity",
        "offer",
        role,
        "--handoff",
        handoff,
        session="session-b",
    )
    assert refused.returncode == 3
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
    refused = run_ws(
        workspace,
        "identity",
        "accept",
        role,
        "--synthesis",
        "self acceptance",
        session="session-a",
    )
    assert refused.returncode == 3
    withdrawn = run_ws(
        workspace,
        "identity",
        "withdraw",
        role,
        "--reason",
        "stay in this session",
        session="session-a",
    )
    assert withdrawn.ok, withdrawn.stderr
    shown = run_ws(workspace, "identity", "show", role, session=None).stdout
    assert "state: active" in shown
    assert "holder: session-a" in shown
    assert "open offer: none" in shown
    history = run_ws(workspace, "identity", "history", role, session=None).stdout
    assert "withdraw" in history and "reason=stay in this session" in history
    refused = run_ws(
        workspace,
        "identity",
        "accept",
        role,
        "--synthesis",
        "late acceptance",
        session="session-b",
    )
    assert refused.returncode == 3
    assert run_ws(workspace, "identity", "check", session=None).ok
