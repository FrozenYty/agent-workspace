from datetime import datetime, timedelta, timezone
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


def _tenure_for_role(workspace: Path, role: str) -> Path:
    matches = [
        path
        for path in (workspace / ".agents" / "identity" / "tenures").glob("*.md")
        if _fields(path).get("role") == role
    ]
    assert len(matches) == 1, matches
    return matches[0]


def _set_event_at(workspace: Path, role: str, ordinal: int, value: str) -> None:
    path = _tenure_for_role(workspace, role)
    lines = path.read_text(encoding="utf-8").splitlines()
    in_events = False
    seen = 0
    for index, line in enumerate(lines):
        if line.startswith("## "):
            in_events = line.strip() == "## Events"
            continue
        if not in_events:
            continue
        if line.startswith("- "):
            seen += 1
            if seen == ordinal:
                session_text = line.split("[", 1)[1].split("]", 1)[0]
                suffix = line.split("] ", 1)[1]
                lines[index] = f"- {value} [{session_text}] {suffix}"
                path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
                return
    raise AssertionError("event ordinal not found")


def _stamp(moment: datetime) -> str:
    return moment.astimezone().isoformat(timespec="seconds")


def _synthetic_id(prefix: str, moment: datetime, suffix: str) -> str:
    stamp = moment.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{prefix}{stamp}{suffix}"


def _set_tenure_id(workspace: Path, role: str, new_id: str) -> Path:
    path = _tenure_for_role(workspace, role)
    old_id = _fields(path)["id"]
    new_path = path.parent / f"{new_id}.md"
    assert not new_path.exists()
    text = path.read_text(encoding="utf-8").replace(f"id: {old_id}\n", f"id: {new_id}\n", 1)
    new_path.write_text(text, encoding="utf-8", newline="\n")
    path.unlink()
    return new_path


def _set_role_id(workspace: Path, old_role: str, new_role: str) -> None:
    roles = workspace / ".agents" / "identity" / "roles"
    old_path = roles / f"{old_role}.md"
    new_path = roles / f"{new_role}.md"
    tenure_path = _tenure_for_role(workspace, old_role)
    assert not new_path.exists()
    card = old_path.read_text(encoding="utf-8")
    tenure = tenure_path.read_text(encoding="utf-8")
    assert f"role: {old_role}\n" in tenure
    new_path.write_text(card, encoding="utf-8", newline="\n")
    tenure_path.write_text(
        tenure.replace(f"role: {old_role}\n", f"role: {new_role}\n", 1),
        encoding="utf-8",
        newline="\n",
    )
    old_path.unlink()


def test_history_orders_by_at_then_tenure_and_windows_by_local_date(workspace):
    first = create_identity(workspace, "First role")
    second = create_identity(workspace, "Second role")
    assert run_ws(workspace, "identity", "assume", first, session="session-a").ok
    assert run_ws(workspace, "identity", "assume", second, session="session-b").ok
    now = datetime.now().astimezone()
    _set_event_at(workspace, first, 1, _stamp(now - timedelta(hours=1)))
    _set_event_at(workspace, second, 1, _stamp(now - timedelta(hours=2)))
    assert run_ws(workspace, "identity", "fold", session=None).ok
    assert run_ws(workspace, "identity", "check", session=None).ok

    history = run_ws(workspace, "identity", "read", "history", session=None).stdout
    rows = [line for line in history.splitlines() if line.startswith("| assume |")]
    assert len(rows) == 2
    assert f"`{second}`" in rows[0]
    assert f"`{first}`" in rows[1]
    assert "- Assumes: 2" in history

    same = _stamp(now - timedelta(hours=3))
    _set_event_at(workspace, first, 1, same)
    _set_event_at(workspace, second, 1, same)
    # TEN-ID order is deliberately the reverse of role/creation order.
    assert first < second
    first_tenure = _set_tenure_id(
        workspace, first, _synthetic_id("TEN", now - timedelta(days=2), "BBBB")
    )
    second_tenure = _set_tenure_id(
        workspace, second, _synthetic_id("TEN", now - timedelta(days=2), "AAAA")
    )
    assert second_tenure.stem < first_tenure.stem
    assert run_ws(workspace, "identity", "fold", session=None).ok
    assert run_ws(workspace, "identity", "check", session=None).ok
    tied = [
        line
        for line in run_ws(workspace, "identity", "read", "history", session=None).stdout.splitlines()
        if line.startswith("| assume |")
    ]
    assert f"`{second}`" in tied[0]
    assert f"`{first}`" in tied[1]

    # move the first role's event outside the default 30-day window; Counts stay total
    _set_event_at(workspace, first, 1, _stamp(now - timedelta(days=60)))
    assert run_ws(workspace, "identity", "fold", session=None).ok
    assert run_ws(workspace, "identity", "check", session=None).ok
    default = run_ws(workspace, "identity", "read", "history", session=None).stdout
    assert "Window: last 30 days." in default
    assert "1 shown; 2 events total." in default
    assert f"`{second}`" in default and f"`{first}`" not in default
    assert "- Assumes: 2" in default

    all_events = run_ws(workspace, "identity", "read", "history", "--all", session=None).stdout
    assert "All tenure events." in all_events
    assert f"`{first}`" in all_events and f"`{second}`" in all_events
    narrow = run_ws(workspace, "identity", "read", "history", "--days", "90", session=None).stdout
    assert "Window: last 90 days." in narrow
    assert "2 shown; 2 events total." in narrow
    assert f"`{first}`" in narrow and f"`{second}`" in narrow

    per_role = run_ws(workspace, "identity", "history", first, session=None).stdout.splitlines()
    assert len(per_role) == 1
    assert per_role[0].startswith(first_tenure.stem)


def test_history_tie_inside_one_tenure_uses_line_order(workspace):
    role = create_identity(workspace)
    assert run_ws(workspace, "identity", "assume", role, session="session-a").ok
    handoff = _handoff(workspace)
    assert run_ws(
        workspace, "identity", "offer", role, "--handoff", handoff, session="session-a"
    ).ok
    now = datetime.now().astimezone()
    same = _stamp(now - timedelta(minutes=5))
    _set_event_at(workspace, role, 1, same)
    _set_event_at(workspace, role, 2, same)
    assert run_ws(workspace, "identity", "fold", session=None).ok
    assert run_ws(workspace, "identity", "check", session=None).ok
    rows = [
        line
        for line in run_ws(workspace, "identity", "read", "history", "--all", session=None).stdout.splitlines()
        if line.startswith("| assume |") or line.startswith("| offer |")
    ]
    assert len(rows) == 2
    assert rows[0].startswith("| assume |") and rows[1].startswith("| offer |")
    assert "`session-a` → `session-a`" in rows[1]
    per_role = run_ws(workspace, "identity", "history", role, session=None).stdout.splitlines()
    assert len(per_role) == 2
    assert " assume " in per_role[0] and " offer " in per_role[1]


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
    synthetic = _synthetic_id(
        "PER", datetime.now().astimezone() - timedelta(days=2), "AAAA"
    )
    assert synthetic < first < second < third
    _set_role_id(workspace, second, synthetic)
    second = synthetic
    handoff = _handoff(workspace)
    assert run_ws(workspace, "identity", "offer", first, "--handoff", handoff, session="session-a").ok
    assert run_ws(workspace, "identity", "fold", session=None).ok

    current = run_ws(workspace, "identity", "read", "current", session=None).stdout
    active_rows = [
        line
        for line in current.splitlines()
        if line.startswith("| `PER") and "`TEN" in line
    ]
    assert active_rows[0].startswith(f"| `{second}`")
    assert active_rows[1].startswith(f"| `{first}`")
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
