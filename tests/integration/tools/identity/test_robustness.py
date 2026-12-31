from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Thread
import time

from tests.support import create_identity, fill_handoff, run_ws


def _handoff(workspace: Path, session: str = "session-a") -> str:
    created = run_ws(
        workspace,
        "state",
        "handoff",
        "new",
        "--title",
        "Robustness relay",
        session=session,
    )
    assert created.ok, created.stderr
    handoff = created.stdout.strip().splitlines()[-1]
    fill_handoff(workspace, handoff)
    return handoff


def test_custom_session_ids_are_accepted_from_the_registry(workspace):
    role = create_identity(workspace)
    first = "thread-42"
    second = "harness:run-7"
    assert run_ws(workspace, "identity", "assume", role, session=first).ok
    handoff = _handoff(workspace, session=first)
    assert run_ws(workspace, "identity", "offer", role, "--handoff", handoff, session=first).ok
    accepted = run_ws(
        workspace,
        "identity",
        "accept",
        role,
        "--synthesis",
        "I accept the role and handoff.",
        session=second,
    )
    assert accepted.ok, accepted.stderr
    assert run_ws(workspace, "identity", "check", session=None).ok
    shown = run_ws(workspace, "identity", "show", role, session=None).stdout
    assert f"holder: {second}" in shown
    brief = run_ws(workspace, "identity", "brief", session=second)
    assert brief.ok, brief.stderr
    assert f"holder: {second}" in brief.stdout
    assert "# V.E.S.T.A." in brief.stdout
    assert run_ws(workspace, "identity", "brief", session=first).stdout.count("# V.E.S.T.A.") == 0


def test_free_text_values_round_trip_through_events(workspace):
    role = create_identity(workspace)
    assert run_ws(workspace, "identity", "assume", role, session="session-a").ok
    handoff = _handoff(workspace, session="session-a")
    for reason in ("~", "|"):
        assert run_ws(workspace, "identity", "offer", role, "--handoff", handoff, session="session-a").ok
        withdrawn = run_ws(
            workspace,
            "identity",
            "withdraw",
            role,
            "--reason",
            reason,
            session="session-a",
        )
        assert withdrawn.ok, (reason, withdrawn.stderr)
        assert run_ws(workspace, "identity", "check", session=None).ok

    assert run_ws(workspace, "identity", "offer", role, "--handoff", handoff, session="session-a").ok
    accepted = run_ws(
        workspace,
        "identity",
        "accept",
        role,
        "--synthesis",
        '"I accept"',
        session="session-b",
    )
    assert accepted.ok, accepted.stderr
    released = run_ws(
        workspace,
        "identity",
        "release",
        role,
        "--reason",
        "null",
        session="session-b",
    )
    assert released.ok, released.stderr
    assert run_ws(workspace, "identity", "check", session=None).ok
    history = run_ws(workspace, "identity", "history", role, session=None).stdout
    assert "reason=~" in history
    assert "reason=|" in history
    assert 'synthesis="I accept"' in history
    assert "reason=null" in history
    shown = run_ws(workspace, "identity", "show", role, session=None).stdout
    assert "state: vacant" in shown


def test_concurrent_assume_serializes_and_records_one_tenure(workspace):
    role = create_identity(workspace)

    def assume(session: str):
        return run_ws(
            workspace,
            "identity",
            "assume",
            role,
            session=session,
            real_cli=True,
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = [future.result() for future in (
            pool.submit(assume, "session-a"),
            pool.submit(assume, "session-b"),
        )]
    winners = [result for result in results if result.ok]
    assert len(winners) == 1, [(result.returncode, result.stdout, result.stderr) for result in results]
    loser = next(result for result in results if not result.ok)
    assert loser.returncode == 3
    assert "not vacant" in loser.stderr or "not vacant" in loser.stdout
    tenures = workspace / ".agents" / "identity" / "tenures"
    assert len(list(tenures.glob("*.md"))) == 1
    assert run_ws(workspace, "identity", "check", session=None).ok
    current = run_ws(workspace, "identity", "read", "current", session=None).stdout
    assert f"`{role}`" in current
    assert "- Active: 1" in current


def test_readers_briefly_retry_while_a_new_role_pair_is_published(workspace):
    role = create_identity(workspace)
    assert run_ws(workspace, "identity", "assume", role, session="session-a").ok
    tenure_path = next(
        path
        for path in (workspace / ".agents" / "identity" / "tenures").glob("*.md")
        if f"role: {role}" in path.read_text(encoding="utf-8")
    )
    original = tenure_path.read_text(encoding="utf-8")
    tenure_path.unlink()

    def restore():
        time.sleep(0.06)
        tenure_path.write_text(original, encoding="utf-8", newline="\n")

    restorer = Thread(target=restore)
    restorer.start()
    try:
        brief = run_ws(workspace, "identity", "brief", session="session-a")
    finally:
        restorer.join()
    assert brief.ok, brief.stdout + brief.stderr
    assert "holder: session-a" in brief.stdout
    assert run_ws(workspace, "identity", "check", session=None).ok
