import pytest

from tools import lib


def test_first_h1_returns_the_heading_without_markup():
    assert lib.first_h1("intro\n\n# Title\n") == "Title"


def test_first_h1_returns_none_when_absent():
    assert lib.first_h1("## Not an H1\n") is None


def test_sections_keeps_content_by_heading():
    body = "# T\n\n## A\n\nalpha\n\n## B\n\nbeta\n"
    assert lib.sections(body) == {"A": "alpha", "B": "beta"}


def test_append_to_section_inserts_before_the_next_heading():
    body = "# T\n\n## A\n\nalpha\n\n## B\n\nbeta\n"
    updated = lib.append_to_section(body, "A", "- new")
    assert "alpha\n- new\n\n## B" in updated
    assert updated.index("- new") < updated.index("## B")


def test_append_to_missing_section_is_rejected():
    with pytest.raises(lib.UsageError, match="missing"):
        lib.append_to_section("# T\n", "Missing", "- line")


def test_prefix_registry_flattens_groups():
    config = {
        "ids": {
            "prefixes": {
                "state": {"TSK": "task"},
                "TMP": "scratch",
            }
        }
    }
    assert lib.prefix_registry(config) == {"TSK": "task", "TMP": "scratch"}


def test_root_command_requires_repo_command():
    assert lib.root_command({"repo": {"command": "workspace"}}) == "workspace"
    with pytest.raises(lib.UsageError, match="repo.*command"):
        lib.root_command({})


def test_canonical_tool_order_is_base_then_required_then_optional():
    metadata = {
        "memory": (None, True),
        "state": (None, False),
        "host": (10, False),
        "handbook": (None, False),
        "identity": (None, True),
        "tmp": (None, False),
        "update": (None, False),
        "check": (20, False),
    }
    assert lib.canonical_tool_order(metadata) == [
        "host",
        "check",
        "handbook",
        "state",
        "tmp",
        "update",
        "identity",
        "memory",
    ]
    assert lib.canonical_tool_order(
        {"tmp": (None, False), "host": (10, False), "state": (None, False), "check": (20, False)}
    ) == ["host", "check", "state", "tmp"]
    assert lib.canonical_tool_order(
        {
            "host": (10, False),
            "gate": (15, False),
            "check": (20, False),
            "audit": (None, False),
            "state": (None, False),
            "aaa": (None, True),
        }
    ) == ["host", "gate", "check", "audit", "state", "aaa"]


def test_id_timestamp_accepts_a_three_letter_prefix():
    assert lib.id_timestamp("TSK20261211T123456ZAAAA") == "20261211T123456Z"
    assert lib.id_timestamp("not-an-id") is None


def test_english_detection_ignores_ascii_and_rejects_cjk():
    assert lib.is_english("plain English")
    assert not lib.is_english("中文")
