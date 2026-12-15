from tests.support import run_ws


def _edit(path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text, (path, old)
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def test_tool_must_declare_protocol_and_not_stm(workspace):
    _edit(workspace / "tools" / "host" / "tool.toml", 'protocol = "none"', 'stm = "none"')
    result = run_ws(workspace, "check", session=None)
    assert result.returncode == 1
    assert "PROTO-1" in result.stdout
    assert "declare protocol, not stm" in result.stdout


def test_protocol_none_rejects_protocol_files(workspace):
    (workspace / "tools" / "host" / "stm.md").write_text("# matrix: none\n", encoding="utf-8")
    result = run_ws(workspace, "check", session=None)
    assert result.returncode == 1
    assert "PROTO-2" in result.stdout


def test_single_protocol_manifest_and_stm_pair(workspace):
    (workspace / "tools" / "memory" / "stm.md").unlink()
    result = run_ws(workspace, "check", session=None)
    assert result.returncode == 1
    assert "STM-2" in result.stdout


def test_protocol_manifest_must_agree_with_stm(workspace):
    _edit(workspace / "tools" / "memory" / "stm.md", "initial: candidate", "initial: verified")
    result = run_ws(workspace, "check", session=None)
    assert result.returncode == 1
    assert "STM-4" in result.stdout


def test_protocol_manifest_surface_must_match_tool(workspace):
    _edit(workspace / "tools" / "memory" / "protocol.toml", 'surface = "memory"', 'surface = "state"')
    result = run_ws(workspace, "check", session=None)
    assert result.returncode == 1
    assert "PROTO-3" in result.stdout


def test_stm_event_must_name_a_protocol_command(workspace):
    path = workspace / "tools" / "memory" / "stm.md"
    text = path.read_text(encoding="utf-8")
    text = text.replace("| state \\ event | verify | reverify |", "| state \\ event | verify | bogus |")
    text = text.replace("- `reverify` — a session re-verifies", "- `bogus` — a session re-verifies")
    path.write_text(text, encoding="utf-8")
    result = run_ws(workspace, "check", session=None)
    assert result.returncode == 1
    assert "STM-5" in result.stdout
