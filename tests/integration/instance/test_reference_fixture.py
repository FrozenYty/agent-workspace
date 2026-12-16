from tests.support import normalize_reference


def test_normalization_resets_instance_owned_configuration_and_data(workspace):
    config = workspace / "config.toml"
    text = config.read_text(encoding="utf-8")
    text = text.replace("[tools.handbook]\nenabled = false", "[tools.handbook]\nenabled = true", 1)
    config.write_text(text, encoding="utf-8", newline="\n")

    handbook = workspace / ".agents" / "handbook"
    handbook.mkdir(parents=True)
    (handbook / "entry.md").write_text("user data\n", encoding="utf-8")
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
    assert "[tools.handbook]\nenabled = false" in normalized
    assert 'name = "generic"' in normalized
    assert 'session_env = "WORKSPACE_SESSION_ID"' in normalized
    assert not handbook.exists()
    assert not entries.exists()
    assert "session-local" not in sessions.read_text(encoding="utf-8")
