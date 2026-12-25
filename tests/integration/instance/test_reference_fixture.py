from tests.support import normalize_reference, tool_names


def test_normalization_resets_instance_owned_configuration_and_data(workspace):
    config = workspace / "config.toml"
    text = config.read_text(encoding="utf-8")
    text = text.replace("[tools.identity]\nenabled = false", "[tools.identity]\nenabled = true", 1)
    text += "\n[tools.handbook]\nenabled = true\n"
    config.write_text(text, encoding="utf-8", newline="\n")

    handbook = workspace / ".agents" / "handbook"
    handbook.mkdir(parents=True)
    (handbook / "entries").mkdir()
    (handbook / "entries" / "HBK20261214T000000ZAAAA").mkdir()
    (handbook / "entries" / "HBK20261214T000000ZAAAA" / "page.md").write_text(
        "---\nstatus: active\n---\n\n# User page\n", encoding="utf-8"
    )
    entries = workspace / ".agents" / "state" / "entries"
    entries.mkdir(parents=True)
    (entries / "TSK20261214T000000ZAAAA.md").write_text("user record\n", encoding="utf-8")
    sessions = workspace / ".agents" / "sessions.md"
    sessions.write_text(
        sessions.read_text(encoding="utf-8").rstrip()
        + "\n| `session-local` | 2026-12-14T00:00:00+08:00 |\n",
        encoding="utf-8",
        newline="\n",
    )

    normalize_reference(workspace)

    normalized = config.read_text(encoding="utf-8")
    assert "[tools.identity]\nenabled = false" in normalized
    assert "[tools.handbook]" not in normalized
    assert 'name = "generic"' in normalized
    assert 'session_env = "WORKSPACE_SESSION_ID"' in normalized
    assert not handbook.exists()
    assert "handbook" in tool_names(workspace)
    assert not entries.exists()
    assert "session-local" not in sessions.read_text(encoding="utf-8")
