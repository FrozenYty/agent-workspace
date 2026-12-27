from __future__ import annotations

import json
import re

import pytest

from tests.support import run_ws

WS_STARTUP = (
    "startup — run these steps in ascending order\n"
    "\n"
    "  10  python tools/tools.py state read\n"
    "      Print a generated view.\n"
    "      owner: tools/state/README.md#start\n"
    "\n"
    "  20  python tools/tools.py handbook routes\n"
    "      Print active routes, page paths and their triggers.\n"
    "      owner: tools/handbook/README.md#start\n"
    "\n"
    "  30  python tools/tools.py check\n"
    "      Run every check.\n"
    "      owner: tools/check/README.md#start\n"
    "\n"
    "  40  python tools/tools.py spec\n"
    "      Show enabled commands for this instance.\n"
    "      owner: tools/README.md#start\n"
    "\n"
    "  50  python tools/tools.py update notice\n"
    "      Print a cached notice when a newer template release is available.\n"
    "      owner: tools/update/README.md#start\n"
)

WS_STARTUP_ENABLED = (
    "startup — run these steps in ascending order\n"
    "\n"
    "  10  python tools/tools.py state read\n"
    "      Print a generated view.\n"
    "      owner: tools/state/README.md#start\n"
    "\n"
    "  15  python tools/tools.py identity read\n"
    "      Print a generated lease view.\n"
    "      owner: tools/identity/README.md#start\n"
    "\n"
    "  20  python tools/tools.py handbook routes\n"
    "      Print active routes, page paths and their triggers.\n"
    "      owner: tools/handbook/README.md#start\n"
    "\n"
    "  25  python tools/tools.py memory list\n"
    "      Print the active index or the retired view.\n"
    "      owner: tools/memory/README.md#start\n"
    "\n"
    "  30  python tools/tools.py check\n"
    "      Run every check.\n"
    "      owner: tools/check/README.md#start\n"
    "\n"
    "  40  python tools/tools.py spec\n"
    "      Show enabled commands for this instance.\n"
    "      owner: tools/README.md#start\n"
    "\n"
    "  50  python tools/tools.py update notice\n"
    "      Print a cached notice when a newer template release is available.\n"
    "      owner: tools/update/README.md#start\n"
)

WS_FINISH = (
    "finish — run these steps in ascending order\n"
    "\n"
    "  10  python tools/tools.py check\n"
    "      Run every check.\n"
    "      owner: tools/check/README.md#finish\n"
)

WS_FINISH_ENABLED = (
    "finish — run these steps in ascending order\n"
    "\n"
    "  10  python tools/tools.py check\n"
    "      Run every check.\n"
    "      owner: tools/check/README.md#finish\n"
    "\n"
    "  20  python tools/tools.py memory check\n"
    "      Validate entries, citations, recalls and views; report pending recalls for this session.\n"
    "      owner: tools/memory/README.md#finish\n"
    "\n"
    "  30  python tools/tools.py identity check\n"
    "      Validate cards, lease entries and generated views.\n"
    "      owner: tools/identity/README.md#finish\n"
)


def _replace(path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text, f"{old!r} not in {path}"
    path.write_text(text.replace(old, new, 1), encoding="utf-8", newline="\n")


def _state_manifest(workspace):
    return workspace / "tools" / "state" / "tool.toml"


def _update_manifest(workspace):
    return workspace / "tools" / "update" / "tool.toml"


def _memory_manifest(workspace):
    return workspace / "tools" / "memory" / "tool.toml"


def _identity_manifest(workspace):
    return workspace / "tools" / "identity" / "tool.toml"


def _enable_optional(workspace) -> None:
    config = workspace / "config.toml"
    text = config.read_text(encoding="utf-8")
    for name in ("identity", "memory"):
        old = f"[tools.{name}]\nenabled = false"
        assert old in text
        text = text.replace(old, f"[tools.{name}]\nenabled = true", 1)
    config.write_text(text, encoding="utf-8", newline="\n")


def _add_tool(workspace, name: str, *, optional: bool = False) -> None:
    directory = workspace / "tools" / name
    directory.mkdir()
    lines = [
        "schema = 1",
        f'name = "{name}"',
        f'summary = "Temporary {name} tool."',
        f'entry = "{name}.py"',
        'protocol = "none"',
    ]
    if optional:
        lines.append("optional = true")
    lines.extend(
        [
            "",
            "[[commands]]",
            'path = ["ping"]',
            'summary = "Answer ping."',
            "mutates = false",
            "requires_session = false",
        ]
    )
    directory.joinpath("tool.toml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    directory.joinpath(f"{name}.py").write_text(
        "def ping(ctx, argv):\n    return 0\n\nHANDLERS = {('ping',): ping}\n",
        encoding="utf-8",
    )
    directory.joinpath("README.md").write_text(f"# {name}\n", encoding="utf-8")


def _startup_rows(stdout: str) -> list[tuple[int, str]]:
    return [
        (int(match.group(1)), match.group(2))
        for line in stdout.splitlines()
        if (match := re.match(r"^\s*(\d+)\s+python tools/tools\.py (.+)$", line))
    ]


def test_startup_view_is_the_explicit_ascending_checklist(workspace):
    result = run_ws(workspace, "startup", session=None)
    assert result.ok, result.stderr
    assert result.stderr == ""
    assert result.stdout == WS_STARTUP
    extra = run_ws(workspace, "startup", "unexpected", session=None)
    assert extra.returncode == 2
    assert extra.stdout == ""
    assert extra.stderr == "workspace: startup: takes no arguments\n"


def test_startup_order_comes_from_explicit_values_not_tool_order(workspace):
    _replace(_state_manifest(workspace), "startup_order = 10", "startup_order = 60")
    _replace(_update_manifest(workspace), "startup_order = 50", "startup_order = 12")
    result = run_ws(workspace, "startup", session=None)
    assert result.ok, result.stderr
    assert _startup_rows(result.stdout) == [
        (12, "update notice"),
        (20, "handbook routes"),
        (30, "check"),
        (40, "spec"),
        (60, "state read"),
    ]


def test_startup_contract_is_absent_from_spec_and_root_help(workspace):
    spec = json.loads(run_ws(workspace, "spec", session=None).stdout)
    assert "startup" not in spec
    assert "finish" not in spec
    for tool in spec["tools"]:
        for command in tool["commands"]:
            assert "startup_order" not in command
            assert "finish_order" not in command
    help_result = run_ws(workspace, "--help", session=None)
    assert help_result.ok, help_result.stderr
    commands = help_result.stdout.split("Commands:", 1)[1]
    names = [line.split()[0] for line in commands.splitlines() if line.strip()]
    assert names == ["host", "check", "handbook", "state", "tmp", "update"]
    assert "startup" not in names
    assert "finish" not in names


@pytest.mark.parametrize(
    ("old", "new", "fragment"),
    [
        ("startup_order = 10", "startup_order = 0", "startup_order must be a positive integer"),
        ("startup_order = 10", "startup_order = true", "startup_order must be a positive integer"),
        ("startup_order = 10", "startup_order = 30", "startup_order 30 is already used by"),
        ("startup_order = 10", "startup_order = 40", "already used by kernel spec"),
        ("requires_session = false", "requires_session = true", "must not require a session"),
    ],
)
def test_invalid_startup_order_declarations_fail_fast(workspace, old, new, fragment):
    _replace(_state_manifest(workspace), old, new)
    result = run_ws(workspace, "startup", session=None)
    assert result.returncode == 2
    assert result.stdout == ""
    assert fragment in result.stderr


def test_startup_command_rejects_required_params(workspace):
    directory = workspace / "tools" / "requires-param"
    directory.mkdir()
    directory.joinpath("tool.toml").write_text(
        "\n".join(
            [
                "schema = 1",
                'name = "requires-param"',
                'summary = "Temporary startup with a required param."',
                'entry = "requires_param.py"',
                'protocol = "none"',
                "",
                "[[commands]]",
                'path = ["go"]',
                'summary = "Go."',
                "mutates = false",
                "requires_session = false",
                "startup_order = 99",
                "[[commands.params]]",
                'name = "target"',
                'kind = "value"',
                "required = true",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    directory.joinpath("requires_param.py").write_text(
        "def go(ctx, argv):\n    return 0\n\nHANDLERS = {('go',): go}\n",
        encoding="utf-8",
    )
    directory.joinpath("README.md").write_text(
        "# requires-param\n\n## Start\n\nRun go.\n", encoding="utf-8"
    )
    result = run_ws(workspace, "startup", session=None)
    assert result.returncode == 2
    assert "must not have required params" in result.stderr


def test_disabled_optional_startup_orders_are_validated_and_excluded(workspace):
    _add_tool(workspace, "aaa", optional=True)
    _replace(
        workspace / "tools" / "aaa" / "tool.toml",
        "requires_session = false\n",
        "requires_session = false\nstartup_order = 99\n",
    )
    disabled = run_ws(workspace, "startup", session=None)
    assert disabled.ok, disabled.stderr
    assert "99" not in disabled.stdout
    assert "aaa ping" not in disabled.stdout

    _replace(
        workspace / "tools" / "aaa" / "tool.toml",
        "startup_order = 99",
        "startup_order = 0",
    )
    invalid = run_ws(workspace, "startup", session=None)
    assert invalid.returncode == 2
    assert "startup_order must be a positive integer" in invalid.stderr
    _replace(
        workspace / "tools" / "aaa" / "tool.toml",
        "startup_order = 0",
        "startup_order = 99",
    )

    config = workspace / "config.toml"
    config.write_text(
        config.read_text(encoding="utf-8") + "\n[tools.aaa]\nenabled = true\n",
        encoding="utf-8",
        newline="\n",
    )
    enabled = run_ws(workspace, "startup", session=None)
    assert enabled.ok, enabled.stderr
    assert (99, "aaa ping") in _startup_rows(enabled.stdout)

    _replace(
        workspace / "tools" / "aaa" / "tool.toml",
        "startup_order = 99",
        "startup_order = 10",
    )
    duplicate = run_ws(workspace, "startup", session=None)
    assert duplicate.returncode == 2
    assert "startup_order 10 is already used by" in duplicate.stderr


def test_dynamic_commands_cannot_declare_startup_order(workspace):
    directory = workspace / "tools" / "dynamic"
    directory.mkdir()
    directory.joinpath("tool.toml").write_text(
        "\n".join(
            [
                "schema = 1",
                'name = "dynamic"',
                'summary = "Temporary dynamic tool."',
                'entry = "dynamic.py"',
                'protocol = "none"',
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    directory.joinpath("dynamic.py").write_text(
        "def dyn(ctx, argv):\n    return 0\n\n"
        "def extra_commands(ctx):\n"
        "    return [{'path': ['dyn'], 'summary': 'Dynamic command.', "
        "'mutates': False, 'handler': dyn, 'startup_order': 99}]\n\n"
        "HANDLERS = {}\n",
        encoding="utf-8",
    )
    directory.joinpath("README.md").write_text("# dynamic\n", encoding="utf-8")
    result = run_ws(workspace, "startup", session=None)
    assert result.returncode == 2
    assert "startup_order is only allowed on manifest commands" in result.stderr


def test_protocol_commands_cannot_declare_startup_order(workspace):
    protocol = workspace / "tools" / "handbook" / "protocol.toml"
    text = protocol.read_text(encoding="utf-8")
    assert "[[commands]]" in text
    protocol.write_text(
        text.replace("[[commands]]\n", "[[commands]]\nstartup_order = 60\n", 1),
        encoding="utf-8",
        newline="\n",
    )
    result = run_ws(workspace, "startup", session=None)
    assert result.returncode == 2
    assert "startup_order is only allowed on tool.toml commands" in result.stderr


def test_duplicate_static_command_paths_are_rejected(workspace):
    manifest = _state_manifest(workspace)
    text = manifest.read_text(encoding="utf-8")
    manifest.write_text(
        text
        + "\n[[commands]]\n"
        + 'path = ["read"]\n'
        + 'summary = "Duplicate state read."\n'
        + "mutates = false\n"
        + "requires_session = false\n",
        encoding="utf-8",
        newline="\n",
    )
    result = run_ws(workspace, "startup", session=None)
    assert result.returncode == 2
    assert "duplicate command read" in result.stderr


def test_startup_view_without_tool_steps_still_lists_the_kernel_spec_step(workspace):
    for relative in (
        "tools/state/tool.toml",
        "tools/handbook/tool.toml",
        "tools/check/tool.toml",
        "tools/update/tool.toml",
    ):
        path = workspace / relative
        lines = [
            line
            for line in path.read_text(encoding="utf-8").splitlines()
            if not line.startswith("startup_order = ")
        ]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    result = run_ws(workspace, "startup", session=None)
    assert result.ok, result.stderr
    assert _startup_rows(result.stdout) == [(40, "spec")]


def test_tmp_kind_commands_cannot_declare_startup_order(workspace):
    kind = workspace / "tools" / "tmp" / "kinds" / "scratch" / "kind.toml"
    text = kind.read_text(encoding="utf-8")
    assert '[[commands]]\nname = "new"' in text
    kind.write_text(
        text.replace('[[commands]]\nname = "new"', '[[commands]]\nname = "new"\nstartup_order = 60', 1),
        encoding="utf-8",
        newline="\n",
    )
    result = run_ws(workspace, "startup", session=None)
    assert result.returncode == 2
    assert "startup_order is only allowed on tool.toml commands" in result.stderr


def test_startup_enabled_optional_tools_add_read_only_views(workspace):
    _enable_optional(workspace)
    result = run_ws(workspace, "startup", session=None)
    assert result.ok, result.stderr
    assert result.stderr == ""
    assert result.stdout == WS_STARTUP_ENABLED


def test_finish_view_is_the_explicit_ascending_checklist(workspace):
    result = run_ws(workspace, "finish", session=None)
    assert result.ok, result.stderr
    assert result.stderr == ""
    assert result.stdout == WS_FINISH
    extra = run_ws(workspace, "finish", "unexpected", session=None)
    assert extra.returncode == 2
    assert extra.stdout == ""
    assert extra.stderr == "workspace: finish: takes no arguments\n"


def test_finish_view_enabled_optional_tools_add_read_only_checks(workspace):
    _enable_optional(workspace)
    result = run_ws(workspace, "finish", session=None)
    assert result.ok, result.stderr
    assert result.stderr == ""
    assert result.stdout == WS_FINISH_ENABLED


def test_finish_order_comes_from_explicit_values_not_tool_order(workspace):
    _enable_optional(workspace)
    _replace(workspace / "tools" / "check" / "tool.toml", "finish_order = 10", "finish_order = 40")
    _replace(_memory_manifest(workspace), "finish_order = 20", "finish_order = 15")
    _replace(_identity_manifest(workspace), "finish_order = 30", "finish_order = 25")
    result = run_ws(workspace, "finish", session=None)
    assert result.ok, result.stderr
    assert _startup_rows(result.stdout) == [
        (15, "memory check"),
        (25, "identity check"),
        (40, "check"),
    ]


@pytest.mark.parametrize(
    ("old", "new", "fragment"),
    [
        ("finish_order = 10", "finish_order = 0", "finish_order must be a positive integer"),
        ("finish_order = 10", "finish_order = true", "finish_order must be a positive integer"),
        ("finish_order = 10", "finish_order = 20", "finish_order 20 is already used by"),
        ("finish_order = 10", "finish_order = -1", "finish_order must be a positive integer"),
    ],
)
def test_invalid_finish_order_declarations_fail_fast(workspace, old, new, fragment):
    _replace(workspace / "tools" / "check" / "tool.toml", old, new)
    result = run_ws(workspace, "finish", session=None)
    assert result.returncode == 2
    assert result.stdout == ""
    assert fragment in result.stderr


def test_finish_command_rejects_required_params(workspace):
    directory = workspace / "tools" / "finish-param"
    directory.mkdir()
    directory.joinpath("tool.toml").write_text(
        "\n".join(
            [
                "schema = 1",
                'name = "finish-param"',
                'summary = "Temporary finish with a required param."',
                'entry = "finish_param.py"',
                'protocol = "none"',
                "",
                "[[commands]]",
                'path = ["go"]',
                'summary = "Go."',
                "mutates = false",
                "requires_session = false",
                "finish_order = 99",
                "[[commands.params]]",
                'name = "target"',
                'kind = "value"',
                "required = true",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    directory.joinpath("finish_param.py").write_text(
        "def go(ctx, argv):\n    return 0\n\nHANDLERS = {('go',): go}\n",
        encoding="utf-8",
    )
    directory.joinpath("README.md").write_text(
        "# finish-param\n\n## Finish\n\nRun go.\n", encoding="utf-8"
    )
    result = run_ws(workspace, "finish", session=None)
    assert result.returncode == 2
    assert "must not have required params" in result.stderr


def test_finish_command_must_not_require_a_session(workspace):
    _replace(
        _memory_manifest(workspace),
        "requires_session = false\nfinish_order = 20",
        "requires_session = true\nfinish_order = 20",
    )
    result = run_ws(workspace, "finish", session=None)
    assert result.returncode == 2
    assert "finish_order command check must not require a session" in result.stderr


def test_finish_command_must_not_mutate(workspace):
    _replace(
        _memory_manifest(workspace),
        "mutates = false\nrequires_session = false\nfinish_order = 20",
        "mutates = true\nrequires_session = false\nfinish_order = 20",
    )
    result = run_ws(workspace, "finish", session=None)
    assert result.returncode == 2
    assert "finish_order command check must not mutate" in result.stderr


def test_optional_startup_command_must_not_mutate(workspace):
    _replace(
        _identity_manifest(workspace),
        "mutates = false\nrequires_session = false\nstartup_order = 15",
        "mutates = true\nrequires_session = false\nstartup_order = 15",
    )
    result = run_ws(workspace, "startup", session=None)
    assert result.returncode == 2
    assert "startup_order command read must not mutate" in result.stderr


def test_disabled_optional_finish_orders_are_validated_and_excluded(workspace):
    _add_tool(workspace, "aaa", optional=True)
    path = workspace / "tools" / "aaa" / "tool.toml"
    _replace(path, "requires_session = false\n", "requires_session = false\nfinish_order = 99\n")
    disabled = run_ws(workspace, "finish", session=None)
    assert disabled.ok, disabled.stderr
    assert "99" not in disabled.stdout
    assert "aaa ping" not in disabled.stdout

    _replace(path, "finish_order = 99", "finish_order = 0")
    invalid = run_ws(workspace, "finish", session=None)
    assert invalid.returncode == 2
    assert "finish_order must be a positive integer" in invalid.stderr
    _replace(path, "finish_order = 0", "finish_order = 99")

    config = workspace / "config.toml"
    config.write_text(
        config.read_text(encoding="utf-8") + "\n[tools.aaa]\nenabled = true\n",
        encoding="utf-8",
        newline="\n",
    )
    enabled = run_ws(workspace, "finish", session=None)
    assert enabled.ok, enabled.stderr
    assert (99, "aaa ping") in _startup_rows(enabled.stdout)

    _replace(path, "finish_order = 99", "finish_order = 10")
    duplicate = run_ws(workspace, "finish", session=None)
    assert duplicate.returncode == 2
    assert "finish_order 10 is already used by" in duplicate.stderr


def test_dynamic_commands_cannot_declare_finish_order(workspace):
    directory = workspace / "tools" / "dynamic"
    directory.mkdir()
    directory.joinpath("tool.toml").write_text(
        "\n".join(
            [
                "schema = 1",
                'name = "dynamic"',
                'summary = "Temporary dynamic tool."',
                'entry = "dynamic.py"',
                'protocol = "none"',
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    directory.joinpath("dynamic.py").write_text(
        "def dyn(ctx, argv):\n    return 0\n\n"
        "def extra_commands(ctx):\n"
        "    return [{'path': ['dyn'], 'summary': 'Dynamic command.', "
        "'mutates': False, 'handler': dyn, 'finish_order': 99}]\n\n"
        "HANDLERS = {}\n",
        encoding="utf-8",
    )
    directory.joinpath("README.md").write_text("# dynamic\n", encoding="utf-8")
    result = run_ws(workspace, "finish", session=None)
    assert result.returncode == 2
    assert "finish_order is only allowed on manifest commands" in result.stderr


def test_protocol_commands_cannot_declare_finish_order(workspace):
    protocol = workspace / "tools" / "handbook" / "protocol.toml"
    text = protocol.read_text(encoding="utf-8")
    assert "[[commands]]" in text
    protocol.write_text(
        text.replace("[[commands]]\n", "[[commands]]\nfinish_order = 60\n", 1),
        encoding="utf-8",
        newline="\n",
    )
    result = run_ws(workspace, "finish", session=None)
    assert result.returncode == 2
    assert "finish_order is only allowed on tool.toml commands" in result.stderr


def test_tmp_kind_commands_cannot_declare_finish_order(workspace):
    kind = workspace / "tools" / "tmp" / "kinds" / "scratch" / "kind.toml"
    text = kind.read_text(encoding="utf-8")
    assert '[[commands]]\nname = "new"' in text
    kind.write_text(
        text.replace('[[commands]]\nname = "new"', '[[commands]]\nname = "new"\nfinish_order = 60', 1),
        encoding="utf-8",
        newline="\n",
    )
    result = run_ws(workspace, "finish", session=None)
    assert result.returncode == 2
    assert "finish_order is only allowed on tool.toml commands" in result.stderr


def test_finish_view_without_tool_steps_lists_no_steps(workspace):
    for relative in (
        "tools/check/tool.toml",
        "tools/memory/tool.toml",
        "tools/identity/tool.toml",
    ):
        path = workspace / relative
        lines = [
            line
            for line in path.read_text(encoding="utf-8").splitlines()
            if not line.startswith("finish_order = ")
        ]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    result = run_ws(workspace, "finish", session=None)
    assert result.ok, result.stderr
    assert result.stdout == "finish — run these steps in ascending order\n"


def test_finish_tool_requires_owner_finish_section(workspace):
    readme = workspace / "tools" / "check" / "README.md"
    text = readme.read_text(encoding="utf-8")
    assert "## Finish" in text
    readme.write_text(text.replace("## Finish", "## Finish notes", 1), encoding="utf-8")
    result = run_ws(workspace, "check", session=None)
    assert result.returncode == 1
    assert "tools/check/README.md: FINISH-2" in result.stdout


def test_agents_finish_requires_the_finish_view(workspace):
    agents = workspace / "AGENTS.md"
    text = agents.read_text(encoding="utf-8")
    assert "python tools/tools.py finish" in text
    agents.write_text(
        text.replace("python tools/tools.py finish", "python tools/tools.py spec"),
        encoding="utf-8",
        newline="\n",
    )
    result = run_ws(workspace, "check", session=None)
    assert result.returncode == 1
    assert "ROUTE-5" in result.stdout
    assert "python tools/tools.py finish" in result.stdout


def test_agents_finish_requires_the_ascending_order(workspace):
    agents = workspace / "AGENTS.md"
    text = agents.read_text(encoding="utf-8")
    match = re.search(r"(?m)^## Finish[ \t]*$", text)
    assert match
    before, after = text[: match.end()], text[match.end() :]
    assert "ascending order" in after
    agents.write_text(
        before + after.replace("ascending order", "listed order", 1),
        encoding="utf-8",
        newline="\n",
    )
    result = run_ws(workspace, "check", session=None)
    assert result.returncode == 1
    assert "ROUTE-5" in result.stdout
    assert "ascending order" in result.stdout
