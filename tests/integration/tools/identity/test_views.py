import re

from tests.support import create_identity, enable, fill_succession, run_ws


def test_identity_enablement_requires_no_persona(workspace):
    enable(workspace, "identity")
    assert run_ws(workspace, "state", "fold", session=None).ok
    fold = run_ws(workspace, "identity", "fold", session=None)
    assert fold.ok, fold.stderr
    assert (workspace / ".agents" / "identity" / "current.md").is_file()

    current = run_ws(workspace, "identity", "read", "current", session=None)
    assert current.ok
    assert "- Active: 0" in current.stdout
    assert "- Dormant: 0" in current.stdout
    listed = run_ws(workspace, "identity", "list", session=None)
    assert listed.ok
    assert "identity: no identities" in listed.stdout

    for command in (("state", "check"), ("identity", "check"), ("check",)):
        result = run_ws(workspace, *command, session=None)
        assert result.ok, result.stdout + result.stderr


def test_disabling_identity_with_succession_leaves_state_invalid(workspace):
    identity = create_identity(workspace)
    assert run_ws(workspace, "identity", "assume", identity, session="session-a").ok
    created = run_ws(
        workspace,
        "state",
        "succession",
        "new",
        identity,
        "--title",
        "Identity relay",
        session="session-a",
    )
    assert created.ok, created.stderr
    succession = created.stdout.strip().splitlines()[-1]
    fill_succession(workspace, succession)
    assert run_ws(workspace, "state", "fold", session=None).ok
    assert run_ws(workspace, "state", "check", session=None).ok

    config = workspace / "config.toml"
    text = config.read_text(encoding="utf-8").replace(
        "[tools.identity]\nenabled = true\n", "[tools.identity]\nenabled = false\n", 1
    )
    config.write_text(text, encoding="utf-8")

    result = run_ws(workspace, "state", "check", session=None)
    assert result.returncode == 1
    assert "PARSE-1 unknown protocol 'succession'" in result.stdout


def test_identity_views_and_show(workspace):
    identity = create_identity(workspace)
    result = run_ws(workspace, "identity", "list", session=None)
    assert result.ok, result.stderr
    assert identity in result.stdout
    assert "dormant" in result.stdout

    shown = run_ws(workspace, "identity", "show", identity, session=None)
    assert shown.ok, shown.stderr
    assert shown.stderr == ""
    lines = shown.stdout.splitlines()
    created = re.fullmatch(
        r"created: {11}(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2})", lines[1]
    )
    assert created is not None
    assert lines[:6] == [
        f"id:                {identity}",
        f"created:           {created.group(1)}",
        "display:           V.E.S.T.A.",
        "kind:              persona",
        "lease:             dormant",
        "latest succession: none",
    ]
    assert lines[6] == ""
    assert lines[7] == "# V.E.S.T.A."

    assert run_ws(workspace, "identity", "fold", session=None).ok
    current = run_ws(workspace, "identity", "read", "current", session=None).stdout
    assert "## Counts" in current
    assert "- Active: 0" in current
    assert "- Dormant: 1" in current
    assert "All lease transfers." in run_ws(
        workspace, "identity", "read", "history", "--all", session=None
    ).stdout
    assert "Window: last 1 days." in run_ws(
        workspace, "identity", "read", "history", "--days", "1", session=None
    ).stdout
    assert "no lease entries" in run_ws(workspace, "identity", "history", identity, session=None).stdout
    listed = run_ws(workspace, "identity", "list", session=None).stdout
    assert re.search(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}", listed)
    assert not re.search(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}", listed)
    assert run_ws(workspace, "identity", "check", session=None).ok


def test_identity_views_are_tables_with_escaped_pipes_and_no_empty_tables(workspace):
    identity = create_identity(workspace, "V | E")
    assert run_ws(workspace, "identity", "fold", session=None).ok
    empty_current = run_ws(workspace, "identity", "read", "current", session=None).stdout
    assert "| Identity |" not in empty_current
    empty_history = run_ws(workspace, "identity", "read", "history", "--all", session=None).stdout
    assert "| Type |" not in empty_history

    assert run_ws(workspace, "identity", "assume", identity, session="session-a").ok
    assert run_ws(workspace, "identity", "fold", session=None).ok
    current = run_ws(workspace, "identity", "read", "current", session=None).stdout
    assert "| Identity | Persona | Session | Since |" in current
    current_row = next(line for line in current.splitlines() if identity in line)
    assert "V \\| E" in current_row
    assert "`session-a`" in current_row

    history = run_ws(workspace, "identity", "read", "history", "--all", session=None).stdout
    assert "| Type | Lease | Identity | From → To | At |" in history
    history_row = next(line for line in history.splitlines() if line.startswith("| assume |"))
    assert history_row.startswith("| assume |")
    assert "dormant → `session-a`" in history_row
