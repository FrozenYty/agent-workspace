import time

from tests.support import create_identity, fill_card, fill_succession, identity_id, run_ws


def _new_succession(workspace, identity: str, title: str) -> str:
    result = run_ws(
        workspace, "state", "succession", "new", identity, "--title", title, session="session-a"
    )
    assert result.ok, result.stderr
    succession = result.stdout.strip().splitlines()[-1]
    fill_succession(workspace, succession)
    return succession


def test_succession_orders_by_identity_and_resolution_time(workspace):
    first_identity = create_identity(workspace, "Alpha Steward")
    result = run_ws(workspace, "identity", "new", "--display", "Beta Steward", session=None)
    second_identity = identity_id(result)
    fill_card(workspace, second_identity)
    assert run_ws(workspace, "identity", "check", session=None).ok

    low, high = sorted((first_identity, second_identity))
    high_succession = _new_succession(workspace, high, "High identity offer")
    low_succession = _new_succession(workspace, low, "Low identity offer")
    assert run_ws(workspace, "state", "fold", session=None).ok

    current = run_ws(workspace, "state", "read", "current", session=None).stdout
    ids = [line.split("] ", 1)[1].split(" ", 1)[0] for line in current.splitlines() if line.startswith("- [")]
    assert ids.index(low_succession) < ids.index(high_succession)

    assert run_ws(
        workspace, "state", "succession", "withdraw", low_succession, "--reason", "first resolution", session="session-a"
    ).ok
    time.sleep(1.05)
    assert run_ws(
        workspace, "state", "succession", "withdraw", high_succession, "--reason", "second resolution", session="session-a"
    ).ok
    assert run_ws(workspace, "state", "fold", session=None).ok

    history = run_ws(workspace, "state", "read", "history", session=None).stdout
    ids = [line.split("] ", 1)[1].split(" ", 1)[0] for line in history.splitlines() if line.startswith("- [")]
    assert ids.index(low_succession) < ids.index(high_succession)
