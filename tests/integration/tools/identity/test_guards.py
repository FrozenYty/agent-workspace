import re
from pathlib import Path

from tests.support import create_identity, fill_handoff, run_ws


def _handoff(workspace: Path, session: str = "session-a", title: str = "Relay role") -> str:
    created = run_ws(
        workspace,
        "state",
        "handoff",
        "new",
        "--title",
        title,
        session=session,
    )
    assert created.ok, created.stderr
    handoff = created.stdout.strip().splitlines()[-1]
    fill_handoff(workspace, handoff)
    return handoff


def _fields(path: Path) -> dict[str, str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "---"
    end = lines.index("---", 1)
    values: dict[str, str] = {}
    for line in lines[1:end]:
        key, sep, value = line.partition(":")
        assert sep
        values[key.strip()] = value.strip()
    return values


def _events(workspace: Path) -> list[dict[str, str]]:
    tenures = workspace / ".agents" / "identity" / "tenures"
    pattern = re.compile(r"^- (?P<at>\S+) \[(?P<session>[^\]]+)\] (?P<event>[a-z]+)(?:: (?P<text>.*))?$")
    rows: list[dict[str, str | None]] = []
    for path in sorted(tenures.glob("*.md")):
        fields = _fields(path)
        in_events = False
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("## "):
                in_events = line.strip() == "## Events"
                continue
            if not in_events:
                continue
            match = pattern.match(line.strip())
            if match:
                rows.append({"tenure": fields["id"], **match.groupdict()})
    return rows


def _tenure_path(workspace: Path, role: str) -> Path:
    matches = [
        path
        for path in (workspace / ".agents" / "identity" / "tenures").glob("*.md")
        if _fields(path).get("role") == role
    ]
    assert len(matches) == 1, matches
    return matches[0]


def test_vacant_role_refuses_every_transition_except_assume(workspace):
    role = create_identity(workspace)
    dummy_handoff = "HND20261229T000000ZAAAA"
    attempts = [
        ("offer", role, "--handoff", dummy_handoff, "session-b"),
        ("accept", role, "--synthesis", "take an offer", "session-b"),
        ("withdraw", role, "--reason", "withdraw", "session-b"),
        ("release", role, "--reason", "release", "session-b"),
        ("recover", role, "--reason", "recover", "session-b"),
    ]
    for command, ident, flag, value, session in attempts:
        result = run_ws(workspace, "identity", command, ident, flag, value, session=session)
        assert result.returncode == 3, (command, result.stdout, result.stderr)
        assert "tenure state is invalid" not in result.stderr
    assert _events(workspace) == []

    assumed = run_ws(workspace, "identity", "assume", role, session="session-a")
    assert assumed.ok, assumed.stderr
    tenure_path = _tenure_path(workspace, role)
    assert _fields(tenure_path)["id"] == assumed.stdout.strip()
    assert "# Tenure" in tenure_path.read_text(encoding="utf-8").splitlines()
    events = _events(workspace)
    assert len(events) == 1
    assert events[0]["event"] == "assume"
    assert events[0]["session"] == "session-a"
    assert run_ws(workspace, "identity", "check", session=None).ok


def test_active_and_offered_matrix_guards(workspace):
    role = create_identity(workspace)
    assert run_ws(workspace, "identity", "assume", role, session="session-a").ok
    handoff = _handoff(workspace)

    active_refusals = [
        ("offer", role, "--handoff", handoff, "session-b", 3),
        ("accept", role, "--synthesis", "no offer", "session-b", 3),
        ("withdraw", role, "--reason", "no offer", "session-a", 3),
        ("recover", role, "--reason", "still held", "session-a", 3),
        ("assume", role, None, None, "session-b", 3),
        ("release", role, "--reason", "not holder", "session-b", 3),
    ]
    for command, ident, flag, value, session, code in active_refusals:
        args = ("identity", command, ident)
        if flag:
            args += (flag, value)
        result = run_ws(workspace, *args, session=session)
        assert result.returncode == code, (command, result.stdout, result.stderr)

    offered = run_ws(
        workspace, "identity", "offer", role, "--handoff", handoff, session="session-a"
    )
    assert offered.ok, offered.stderr
    assert len(_events(workspace)) == 2

    offered_refusals = [
        ("offer", role, "--handoff", handoff, "session-a", 3),
        ("release", role, "--reason", "open offer", "session-a", 3),
        ("recover", role, "--reason", "open offer", "session-b", 3),
        ("withdraw", role, "--reason", "not holder", "session-b", 3),
        ("accept", role, "--synthesis", "self accept", "session-a", 3),
        ("assume", role, None, None, "session-b", 3),
    ]
    for command, ident, flag, value, session, code in offered_refusals:
        args = ("identity", command, ident)
        if flag:
            args += (flag, value)
        result = run_ws(workspace, *args, session=session)
        assert result.returncode == code, (command, result.stdout, result.stderr)
    assert len(_events(workspace)) == 2

    accepted = run_ws(
        workspace,
        "identity",
        "accept",
        role,
        "--synthesis",
        "I accept the charter and this handoff.",
        session="session-b",
    )
    assert accepted.ok, accepted.stderr
    history = run_ws(workspace, "identity", "history", role, session=None).stdout
    assert "forced=true" not in history
    assert "session-a -> session-a" in history

    old_holder_refusals = [
        ("offer", role, "--handoff", handoff, "session-a"),
        ("withdraw", role, "--reason", "old holder", "session-a"),
        ("release", role, "--reason", "old holder", "session-a"),
    ]
    for command, ident, flag, value, session in old_holder_refusals:
        result = run_ws(workspace, "identity", command, ident, flag, value, session=session)
        assert result.returncode == 3, (command, result.stdout, result.stderr)
    recovered = run_ws(
        workspace,
        "identity",
        "recover",
        role,
        "--reason",
        "owner asked the previous holder to recover",
        session="session-a",
    )
    assert recovered.ok, recovered.stderr
    history = run_ws(workspace, "identity", "history", role, session=None).stdout
    assert "recover" in history and "forced=true" in history
    assert run_ws(workspace, "identity", "check", session=None).ok


def test_one_role_per_session_and_bound_successor_guards(workspace):
    first = create_identity(workspace, "First role")
    second = create_identity(workspace, "Second role")
    assert run_ws(workspace, "identity", "assume", first, session="session-a").ok
    assert run_ws(workspace, "identity", "assume", second, session="session-b").ok

    bound_refusals = [
        ("assume", first, None, None, "session-b"),
        ("assume", second, None, None, "session-a"),
        ("recover", second, "--reason", "bound actor", "session-a"),
    ]
    for command, ident, flag, value, session in bound_refusals:
        args = ("identity", command, ident)
        if flag:
            args += (flag, value)
        result = run_ws(workspace, *args, session=session)
        assert result.returncode == 3, (command, result.stdout, result.stderr)

    handoff = _handoff(workspace, session="session-b", title="Second role relay")
    assert run_ws(
        workspace, "identity", "offer", second, "--handoff", handoff, session="session-b"
    ).ok
    refused = run_ws(
        workspace,
        "identity",
        "accept",
        second,
        "--synthesis",
        "I am already bound",
        session="session-a",
    )
    assert refused.returncode == 3

    assert run_ws(workspace, "identity", "release", second, "--reason", "stay unbound", session="session-b").returncode == 3
    assert run_ws(workspace, "identity", "withdraw", second, "--reason", "stay unbound", session="session-b").ok
    assert run_ws(workspace, "identity", "release", second, "--reason", "vacate second role", session="session-b").ok
    assert run_ws(workspace, "identity", "check", session=None).ok


def test_event_log_keeps_offer_reuse_and_release_in_line_order(workspace):
    role = create_identity(workspace)
    assert run_ws(workspace, "identity", "assume", role, session="session-a").ok
    handoff = _handoff(workspace)
    assert run_ws(workspace, "identity", "offer", role, "--handoff", handoff, session="session-a").ok
    assert run_ws(workspace, "identity", "withdraw", role, "--reason", "rethink", session="session-a").ok
    assert run_ws(workspace, "identity", "offer", role, "--handoff", handoff, session="session-a").ok
    assert run_ws(
        workspace,
        "identity",
        "accept",
        role,
        "--synthesis",
        "I accept the charter and handoff.",
        session="session-b",
    ).ok
    assert run_ws(workspace, "identity", "release", role, "--reason", "no successor", session="session-b").ok
    assert run_ws(workspace, "identity", "assume", role, session="session-a").ok

    events = _events(workspace)
    assert [event["event"] for event in events] == [
        "assume",
        "offer",
        "withdraw",
        "offer",
        "accept",
        "release",
        "assume",
    ]
    assert [event["session"] for event in events] == [
        "session-a",
        "session-a",
        "session-a",
        "session-a",
        "session-b",
        "session-b",
        "session-a",
    ]
    history = run_ws(workspace, "identity", "read", "history", "--all", session=None).stdout
    assert "`session-a` → `session-b`" in history
    assert "`session-b` → vacant" in history
    assert "vacant → `session-a`" in history
    assert "`session-a` → `session-a`" in history
    assert run_ws(workspace, "identity", "check", session=None).ok


def test_missing_or_empty_arguments_are_usage_errors_and_leave_no_events(workspace):
    role = create_identity(workspace)
    assert run_ws(workspace, "identity", "assume", role, session="session-a").ok
    before = len(_events(workspace))
    cases = [
        (("identity", "offer", role), "session-a"),
        (("identity", "offer", role, "--handoff"), "session-a"),
        (("identity", "accept", role, "--synthesis", "   "), "session-b"),
        (("identity", "withdraw", role, "--reason", ""), "session-a"),
        (("identity", "recover", role, "--reason", "x", "--handoff", "HND20261229T000000ZAAAA"), "session-b"),
        (("identity", "assume", role, "extra"), "session-b"),
        (("identity", "assume", role, "--unknown", "x"), "session-b"),
    ]
    for args, session in cases:
        result = run_ws(workspace, *args, session=session)
        assert result.returncode == 2, (args, result.stdout, result.stderr)
        assert result.stdout == ""
    assert len(_events(workspace)) == before
    assert run_ws(workspace, "identity", "check", session=None).ok
