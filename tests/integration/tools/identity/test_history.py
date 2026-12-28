from datetime import datetime, timedelta
from pathlib import Path

from tests.support import create_identity, fill_handoff, run_ws


def _handoff(workspace: Path, session: str = "session-a") -> str:
    created = run_ws(
        workspace,
        "state",
        "handoff",
        "new",
        "--title",
        "History relay",
        session=session,
    )
    assert created.ok, created.stderr
    handoff = created.stdout.strip().splitlines()[-1]
    fill_handoff(workspace, handoff)
    return handoff


def _fields(path: Path) -> dict[str, str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    end = lines.index("---", 1)
    values: dict[str, str] = {}
    for line in lines[1:end]:
        key, sep, value = line.partition(":")
        assert sep
        values[key.strip()] = value.strip()
    return values


def _set_at(path: Path, value: str) -> None:
    lines = path.read_text(encoding="utf-8").splitlines()
    for index, line in enumerate(lines):
        if line.startswith("at: "):
            lines[index] = f"at: {value}"
            path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
            return
    raise AssertionError("no at field")


def _event_paths(workspace: Path) -> dict[str, Path]:
    tenures = workspace / ".agents" / "identity" / "tenures"
    return {_fields(path)["event"]: path for path in sorted(tenures.glob("*.md"))}


def _stamp(moment: datetime) -> str:
    return moment.astimezone().isoformat(timespec="seconds")


def test_history_orders_by_tenure_id_not_at_and_windows_by_local_date(workspace):
    role = create_identity(workspace)
    assert run_ws(workspace, "identity", "assume", role, session="session-a").ok
    handoff = _handoff(workspace)
    assert run_ws(workspace, "identity", "offer", role, "--handoff", handoff, session="session-a").ok

    now = datetime.now().astimezone()
    paths = _event_paths(workspace)
    assume_path = paths["assume"]
    offer_path = paths["offer"]
    # the later TEN has an earlier at: display order still follows TEN ID
    _set_at(assume_path, _stamp(now - timedelta(hours=1)))
    _set_at(offer_path, _stamp(now - timedelta(hours=2)))
    assert run_ws(workspace, "identity", "fold", session=None).ok
    assert run_ws(workspace, "identity", "check", session=None).ok

    history = run_ws(workspace, "identity", "read", "history", session=None).stdout
    rows = [line for line in history.splitlines() if line.startswith("| assume |") or line.startswith("| offer |")]
    assert rows[0].startswith("| assume |")
    assert rows[1].startswith("| offer |")
    assert "- Assumes: 1" in history
    assert "- Offers: 1" in history

    # move the assume event outside the default 30-day window; it remains in Counts
    _set_at(assume_path, _stamp(now - timedelta(days=60)))
    assert run_ws(workspace, "identity", "fold", session=None).ok
    assert run_ws(workspace, "identity", "check", session=None).ok

    default = run_ws(workspace, "identity", "read", "history", session=None).stdout
    assert "Window: last 30 days." in default
    assert "1 shown; 2 events total." in default
    assert "| offer |" in default
    assert "| assume |" not in default
    assert "- Assumes: 1" in default
    assert "- Offers: 1" in default

    all_events = run_ws(workspace, "identity", "read", "history", "--all", session=None).stdout
    assert "All tenure events." in all_events
    assert "| assume |" in all_events and "| offer |" in all_events
    narrow = run_ws(workspace, "identity", "read", "history", "--days", "90", session=None).stdout
    assert "Window: last 90 days." in narrow
    assert "2 shown; 2 events total." in narrow
    assert "| assume |" in narrow and "| offer |" in narrow

    per_role = run_ws(workspace, "identity", "history", role, session=None).stdout.splitlines()
    assert per_role[0].startswith(assume_path.stem)
    assert per_role[1].startswith(offer_path.stem)


def test_read_flags_and_missing_views_are_usage_errors(workspace):
    role = create_identity(workspace)
    assert run_ws(workspace, "identity", "assume", role, session="session-a").ok
    for args in (
        ("read", "history", "--all", "--days", "2"),
        ("read", "current", "--all"),
        ("read", "current", "--days", "2"),
        ("read", "bogus"),
        ("read", "history", "--days", "0"),
        ("read", "history", "--days", "x"),
        ("read", "history", "--unknown"),
    ):
        result = run_ws(workspace, "identity", *args, session=None)
        assert result.returncode == 2, (args, result.stdout, result.stderr)

    current = workspace / ".agents" / "identity" / "current.md"
    current.unlink()
    result = run_ws(workspace, "identity", "read", "current", session=None)
    assert result.returncode == 2
    assert "identity fold" in result.stderr


def test_current_view_orders_roles_and_counts_offers(workspace):
    first = create_identity(workspace, "First role")
    second = create_identity(workspace, "Second role")
    third = create_identity(workspace, "Third role")
    assert run_ws(workspace, "identity", "assume", first, session="session-a").ok
    assert run_ws(workspace, "identity", "assume", second, session="session-b").ok
    handoff = _handoff(workspace)
    assert run_ws(workspace, "identity", "offer", first, "--handoff", handoff, session="session-a").ok
    assert run_ws(workspace, "identity", "fold", session=None).ok

    current = run_ws(workspace, "identity", "read", "current", session=None).stdout
    active_rows = [
        line
        for line in current.splitlines()
        if line.startswith("| `PER") and "`TEN" in line
    ]
    assert active_rows[0].startswith(f"| `{first}`")
    assert active_rows[1].startswith(f"| `{second}`")
    assert f"`{third}`" not in "\n".join(active_rows)
    offer_rows = [line for line in current.splitlines() if line.startswith("| `PER") and "`HND" in line]
    assert len(offer_rows) == 1 and offer_rows[0].startswith(f"| `{first}`")
    assert "- Roles: 3" in current
    assert "- Active: 2" in current
    assert "- Open offers: 1" in current
    assert "- Vacant: 1" in current

    assert run_ws(
        workspace,
        "identity",
        "accept",
        first,
        "--synthesis",
        "I accept the role and handoff.",
        session="session-c",
    ).ok
    assert run_ws(workspace, "identity", "fold", session=None).ok
    current = run_ws(workspace, "identity", "read", "current", session=None).stdout
    assert f"`session-c`" in current
    assert "## Open offers" not in current
    assert "- Active: 2" in current
    assert "- Open offers: 0" in current
    assert run_ws(workspace, "identity", "check", session=None).ok
