import re
from pathlib import Path

from tests.support import run_ws

ARCH = Path("docs/reference/architecture.md")
IDENTITY = Path("tools/identity/README.md")


def _check(workspace: Path):
    return run_ws(workspace, "check", session=None)


def _rows(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8").splitlines()


def _write(path: Path, lines: list[str]) -> None:
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _swap_rows(path: Path, first: str, second: str) -> None:
    lines = _rows(path)
    left = next(index for index, line in enumerate(lines) if line.startswith(f"| {first} |"))
    right = next(index for index, line in enumerate(lines) if line.startswith(f"| {second} |"))
    lines[left], lines[right] = lines[right], lines[left]
    _write(path, lines)


def _move_block(text: str, header: str, before: str) -> str:
    pattern = re.compile(rf"(?ms)^{re.escape(header)}\n.*?(?=^\[|\Z)")
    match = pattern.search(text)
    assert match is not None, header
    block = match.group(0)
    text = text[: match.start()] + text[match.end() :]
    anchor = f"{before}\n"
    assert anchor in text, before
    return text.replace(anchor, block + anchor, 1)


def test_architecture_table_passes(workspace):
    result = _check(workspace)
    assert result.ok, result.stdout + result.stderr


def test_missing_tool_in_architecture_table_is_rejected(workspace):
    path = workspace / ARCH
    lines = [line for line in _rows(path) if not line.startswith("| handbook |")]
    _write(path, lines)

    result = _check(workspace)

    assert result.returncode == 1
    assert "ARCH-1" in result.stdout
    assert "handbook" in result.stdout


def test_wrong_tool_order_is_rejected(workspace):
    path = workspace / ARCH
    lines = _rows(path)
    handbook = next(index for index, line in enumerate(lines) if line.startswith("| handbook |"))
    identity = next(index for index, line in enumerate(lines) if line.startswith("| identity |"))
    lines[handbook], lines[identity] = lines[identity], lines[handbook]
    _write(path, lines)

    result = _check(workspace)

    assert result.returncode == 1
    assert "ARCH-1" in result.stdout
    assert "order" in result.stdout


def test_readme_tool_order_is_checked(workspace):
    _swap_rows(workspace / "README.md", "handbook", "memory")

    result = _check(workspace)

    assert result.returncode == 1
    assert "README.md: ARCH-1" in result.stdout
    assert "order" in result.stdout


def test_roles_tool_order_is_checked(workspace):
    _swap_rows(workspace / "docs" / "reference" / "roles.md", "host", "check")

    result = _check(workspace)

    assert result.returncode == 1
    assert "docs/reference/roles.md: ARCH-1" in result.stdout
    assert "order" in result.stdout


def test_missing_readme_tools_table_is_rejected(workspace):
    path = workspace / "README.md"
    text = path.read_text(encoding="utf-8").replace("## Tools", "## Tool list", 1)
    path.write_text(text, encoding="utf-8")

    result = _check(workspace)

    assert result.returncode == 1
    assert "README.md: ARCH-1 Tools table is missing" in result.stdout


def test_missing_roles_tools_table_is_rejected(workspace):
    path = workspace / "docs" / "reference" / "roles.md"
    text = path.read_text(encoding="utf-8").replace("## Tools", "## Tool list", 1)
    path.write_text(text, encoding="utf-8")

    result = _check(workspace)

    assert result.returncode == 1
    assert "docs/reference/roles.md: ARCH-1 Tools table is missing" in result.stdout


def test_required_claim_in_tools_table_is_checked(workspace):
    path = workspace / "README.md"
    lines = _rows(path)
    memory = next(index for index, line in enumerate(lines) if line.startswith("| memory |"))
    lines[memory] = lines[memory].replace("| optional |", "| required |", 1)
    _write(path, lines)

    result = _check(workspace)

    assert result.returncode == 1
    assert "README.md: ARCH-1 Required? for 'memory'" in result.stdout


def test_required_claim_for_handbook_is_checked(workspace):
    path = workspace / "README.md"
    lines = _rows(path)
    handbook = next(index for index, line in enumerate(lines) if line.startswith("| handbook |"))
    lines[handbook] = lines[handbook].replace("| required |", "| optional |", 1)
    _write(path, lines)

    result = _check(workspace)

    assert result.returncode == 1
    assert "README.md: ARCH-1 Required? for 'handbook'" in result.stdout


def test_missing_tool_readme_is_rejected(workspace):
    (workspace / "tools" / "handbook" / "README.md").unlink()

    result = _check(workspace)

    assert result.returncode == 1
    assert "tools/handbook/README.md: ARCH-2 owner document is missing" in result.stdout


def test_config_tools_order_is_checked(workspace):
    path = workspace / "config.toml"
    text = _move_block(path.read_text(encoding="utf-8"), "[tools.memory]", "[tools.identity]")
    path.write_text(text, encoding="utf-8")

    result = _check(workspace)

    assert result.returncode == 1
    assert "config.toml: ARCH-3 [tools] order" in result.stdout


def test_config_prefix_order_is_checked(workspace):
    path = workspace / "config.toml"
    text = _move_block(path.read_text(encoding="utf-8"), "[ids.prefixes.handbook]", "[ids.prefixes.tmp]")
    path.write_text(text, encoding="utf-8")

    result = _check(workspace)

    assert result.returncode == 1
    assert "config.toml: ARCH-3 [ids.prefixes] order" in result.stdout


def test_unknown_config_tool_table_is_rejected(workspace):
    path = workspace / "config.toml"
    path.write_text(
        path.read_text(encoding="utf-8") + "\n[tools.ghost]\nenabled = false\n",
        encoding="utf-8",
    )

    result = _check(workspace)

    assert result.returncode == 1
    assert "config.toml: ARCH-3 [tools] names unknown tools" in result.stdout


def test_required_tool_cannot_retain_enabled_switch(workspace):
    path = workspace / "config.toml"
    text = path.read_text(encoding="utf-8").replace(
        "[tools.state]\nhistory_days = 30", "[tools.state]\nenabled = false\nhistory_days = 30", 1
    )
    path.write_text(text, encoding="utf-8")

    result = _check(workspace)

    assert result.returncode == 1
    assert "config.toml: ARCH-3 [tools.state] is required; `enabled` is only for optional tools" in result.stdout


def test_legacy_handbook_enablement_switch_is_rejected(workspace):
    path = workspace / "config.toml"
    path.write_text(
        path.read_text(encoding="utf-8") + "\n[tools.handbook]\nenabled = true\n",
        encoding="utf-8",
    )

    result = _check(workspace)

    assert result.returncode == 1
    assert (
        "config.toml: ARCH-3 [tools.handbook] is required; `enabled` is only for optional tools"
        in result.stdout
    )


def test_optional_enablement_contract_requires_section(workspace):
    path = workspace / IDENTITY
    text = path.read_text(encoding="utf-8").replace("## Enablement", "## Optional setup", 1)
    path.write_text(text, encoding="utf-8")

    result = _check(workspace)

    assert result.returncode == 1
    assert "tools/identity/README.md: ARCH-4 missing `## Enablement` section" in result.stdout


def test_optional_enablement_contract_checks_h3_structure(workspace):
    path = workspace / IDENTITY
    text = path.read_text(encoding="utf-8").replace("### Verify", "### Check", 1)
    path.write_text(text, encoding="utf-8")

    result = _check(workspace)

    assert result.returncode == 1
    assert "tools/identity/README.md: ARCH-4 Enablement H3s" in result.stdout


def test_optional_enablement_contract_rejects_extra_h3(workspace):
    path = workspace / IDENTITY
    text = path.read_text(encoding="utf-8").replace(
        "### Effects\n", "### When to enable\n\nPick this tool when useful.\n\n### Effects\n", 1
    )
    path.write_text(text, encoding="utf-8")

    result = _check(workspace)

    assert result.returncode == 1
    assert "tools/identity/README.md: ARCH-4 Enablement H3s" in result.stdout


def test_optional_enablement_contract_rejects_empty_section(workspace):
    path = workspace / IDENTITY
    lines = _rows(path)
    verify = next(index for index, line in enumerate(lines) if line == "### Verify")
    disable = next(index for index, line in enumerate(lines) if line == "### Disable and roll back")
    _write(path, lines[: verify + 1] + lines[disable:])

    result = _check(workspace)

    assert result.returncode == 1
    assert "tools/identity/README.md: ARCH-4 section 'Verify' is empty" in result.stdout


def test_optional_enablement_contract_requires_config_flags(workspace):
    path = workspace / IDENTITY
    text = path.read_text(encoding="utf-8").replace("enabled = true", "enabled = false", 1)
    path.write_text(text, encoding="utf-8")

    result = _check(workspace)

    assert result.returncode == 1
    assert (
        "tools/identity/README.md: ARCH-4 Enable must contain [tools.identity] with enabled = true"
        in result.stdout
    )


def test_optional_enablement_contract_pairs_config_header_and_flag(workspace):
    path = workspace / IDENTITY
    text = path.read_text(encoding="utf-8").replace(
        "[tools.identity]\nenabled = true", "[tools.other]\nenabled = true", 1
    )
    path.write_text(text, encoding="utf-8")

    result = _check(workspace)

    assert result.returncode == 1
    assert (
        "tools/identity/README.md: ARCH-4 Enable must contain [tools.identity] with enabled = true"
        in result.stdout
    )


def test_optional_enablement_contract_requires_disable_flag(workspace):
    path = workspace / IDENTITY
    text = path.read_text(encoding="utf-8")
    head, tail = text.split("### Disable and roll back", 1)
    assert "[tools.identity]\nenabled = false\n" in tail
    tail = tail.replace(
        "[tools.identity]\nenabled = false\n", "[tools.identity]\nenabled = true\n", 1
    )
    text = head + "### Disable and roll back" + tail
    path.write_text(text, encoding="utf-8")

    result = _check(workspace)

    assert result.returncode == 1
    assert (
        "tools/identity/README.md: ARCH-4 Disable and roll back must contain [tools.identity] "
        "with enabled = false" in result.stdout
    )


def test_optional_enablement_contract_pairs_disable_header_and_flag(workspace):
    path = workspace / IDENTITY
    text = path.read_text(encoding="utf-8")
    head, tail = text.split("### Disable and roll back", 1)
    assert "[tools.identity]\nenabled = false" in tail
    tail = tail.replace(
        "[tools.identity]\nenabled = false", "[tools.other]\nenabled = false", 1
    )
    path.write_text(head + "### Disable and roll back" + tail, encoding="utf-8")

    result = _check(workspace)

    assert result.returncode == 1
    assert (
        "tools/identity/README.md: ARCH-4 Disable and roll back must contain [tools.identity] "
        "with enabled = false" in result.stdout
    )


def test_optional_enablement_contract_requires_policy_link(workspace):
    path = workspace / IDENTITY
    text = path.read_text(encoding="utf-8").replace(
        "[optional-tool policy](../../docs/reference/optional-tools.md)",
        "../../docs/reference/optional-tools.md",
        1,
    )
    path.write_text(text, encoding="utf-8")

    result = _check(workspace)

    assert result.returncode == 1
    assert "tools/identity/README.md: ARCH-4 Enablement must contain a Markdown link" in result.stdout


def test_optional_enablement_contract_ignores_fenced_headings(workspace):
    path = workspace / IDENTITY
    text = path.read_text(encoding="utf-8").replace(
        "### Effects\n",
        "```markdown\n### When to enable\nChoose when useful.\n```\n\n### Effects\n",
        1,
    )
    path.write_text(text, encoding="utf-8")

    result = _check(workspace)

    assert result.ok, result.stdout + result.stderr


def test_optional_enablement_contract_ignores_fenced_h2(workspace):
    path = workspace / IDENTITY
    path.write_text(
        path.read_text(encoding="utf-8") + "\n```markdown\n## Enablement\n```\n",
        encoding="utf-8",
    )

    result = _check(workspace)

    assert result.ok, result.stdout + result.stderr


def test_optional_enablement_contract_allows_optional_when_disabled_last(workspace):
    path = workspace / IDENTITY
    path.write_text(
        path.read_text(encoding="utf-8")
        + "\n### When disabled\n\nAnother tool loses the registration.\n",
        encoding="utf-8",
    )

    result = _check(workspace)

    assert result.ok, result.stdout + result.stderr


def test_optional_enablement_contract_requires_when_disabled_last(workspace):
    path = workspace / IDENTITY
    text = path.read_text(encoding="utf-8").replace(
        "### Disable and roll back",
        "### When disabled\n\nAnother tool loses the registration.\n\n### Disable and roll back",
        1,
    )
    path.write_text(text, encoding="utf-8")

    result = _check(workspace)

    assert result.returncode == 1
    assert "tools/identity/README.md: ARCH-4 Enablement H3s" in result.stdout


def test_optional_enablement_contract_stops_at_next_h2(workspace):
    path = workspace / IDENTITY
    path.write_text(
        path.read_text(encoding="utf-8")
        + "\n## Notes\n\n### Verify\n\nThis is outside Enablement.\n",
        encoding="utf-8",
    )

    result = _check(workspace)

    assert result.ok, result.stdout + result.stderr


def test_optional_enablement_contract_rejects_duplicate_section(workspace):
    path = workspace / IDENTITY
    path.write_text(path.read_text(encoding="utf-8") + "\n## Enablement\n", encoding="utf-8")

    result = _check(workspace)

    assert result.returncode == 1
    assert "tools/identity/README.md: ARCH-4 has 2 `## Enablement` sections" in result.stdout


def test_non_optional_tool_must_not_declare_enablement(workspace):
    path = workspace / "tools" / "host" / "README.md"
    path.write_text(path.read_text(encoding="utf-8") + "\n## Enablement\n", encoding="utf-8")

    result = _check(workspace)

    assert result.returncode == 1
    assert (
        "tools/host/README.md: ARCH-4 non-optional tools must not declare `## Enablement`"
        in result.stdout
    )


def test_handbook_must_not_declare_enablement(workspace):
    path = workspace / "tools" / "handbook" / "README.md"
    path.write_text(path.read_text(encoding="utf-8") + "\n## Enablement\n", encoding="utf-8")

    result = _check(workspace)

    assert result.returncode == 1
    assert (
        "tools/handbook/README.md: ARCH-4 non-optional tools must not declare `## Enablement`"
        in result.stdout
    )


def test_tool_declaring_startup_requires_an_owner_start_section(workspace):
    path = workspace / "tools" / "state" / "README.md"
    text = path.read_text(encoding="utf-8")
    assert "## Start" in text
    path.write_text(text.replace("## Start", "## Start notes", 1), encoding="utf-8")

    result = _check(workspace)

    assert result.returncode == 1
    assert "tools/state/README.md: STARTUP-2" in result.stdout


def _startup_problems(workspace: Path) -> list[str]:
    import importlib.util
    import sys
    import tomllib
    from types import SimpleNamespace

    tools_dir = workspace / "tools"
    if str(tools_dir) not in sys.path:
        sys.path.insert(0, str(tools_dir))
    spec = importlib.util.spec_from_file_location(
        "ws_architecture_startup_unit",
        workspace / "tools" / "check" / "checks" / "architecture.py",
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    config = tomllib.loads((workspace / "config.toml").read_text(encoding="utf-8"))
    kernel = SimpleNamespace(
        startup_steps=lambda ctx, tools: [
            {
                "order": 40,
                "command": ["spec"],
                "summary": "Show enabled commands for this instance.",
                "owner": "tools/README.md#start",
            }
        ]
    )
    ctx = SimpleNamespace(root=workspace, config=config, kernel=kernel)
    return module._startup_problems(ctx)


def test_startup_1_sees_the_kernel_step_in_both_directions(workspace):
    path = workspace / "tools" / "state" / "tool.toml"
    text = path.read_text(encoding="utf-8")
    path.write_text(
        text.replace("startup_order = 10", "startup_order = 40", 1),
        encoding="utf-8",
        newline="\n",
    )
    problems = _startup_problems(workspace)
    assert any("STARTUP-1" in problem and "already used by kernel spec" in problem for problem in problems)


def test_startup_1_rejects_protocol_manifest_startup_order(workspace):
    protocol = workspace / "tools" / "handbook" / "protocol.toml"
    text = protocol.read_text(encoding="utf-8")
    protocol.write_text(
        text.replace("[[commands]]\n", "[[commands]]\nstartup_order = 60\n", 1),
        encoding="utf-8",
        newline="\n",
    )
    problems = _startup_problems(workspace)
    assert any(
        "STARTUP-1" in problem and "only allowed on tool.toml commands" in problem
        for problem in problems
    )


def test_kernel_startup_owner_requires_a_start_section(workspace):
    readme = workspace / "tools" / "README.md"
    text = readme.read_text(encoding="utf-8")
    assert "## Start" in text
    readme.write_text(text.replace("## Start", "## Start notes", 1), encoding="utf-8")
    result = _check(workspace)
    assert result.returncode == 1
    assert "tools/README.md: STARTUP-2" in result.stdout


def _finish_problems(workspace: Path) -> list[str]:
    import importlib.util
    import sys
    import tomllib
    from types import SimpleNamespace

    tools_dir = workspace / "tools"
    if str(tools_dir) not in sys.path:
        sys.path.insert(0, str(tools_dir))
    spec = importlib.util.spec_from_file_location(
        "ws_architecture_finish_unit",
        workspace / "tools" / "check" / "checks" / "architecture.py",
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    config = tomllib.loads((workspace / "config.toml").read_text(encoding="utf-8"))
    kernel = SimpleNamespace(
        finish_steps=lambda ctx, tools: [
            {
                "order": 10,
                "command": ["check"],
                "summary": "Run every check.",
                "owner": "tools/check/README.md#finish",
            }
        ]
    )
    ctx = SimpleNamespace(root=workspace, config=config, kernel=kernel)
    return module._finish_problems(ctx)


def test_finish_1_sees_the_kernel_step_in_both_directions(workspace):
    problems = _finish_problems(workspace)
    assert any(
        "FINISH-1" in problem
        and "finish_order 10 is already used by kernel check" in problem
        for problem in problems
    )


def test_finish_1_rejects_mutating_finish_command(workspace):
    path = workspace / "tools" / "check" / "tool.toml"
    text = path.read_text(encoding="utf-8")
    path.write_text(
        text.replace(
            "mutates = false\nrequires_session = false\nstartup_order = 30\nfinish_order = 10",
            "mutates = true\nrequires_session = false\nstartup_order = 30\nfinish_order = 10",
            1,
        ),
        encoding="utf-8",
        newline="\n",
    )
    problems = _finish_problems(workspace)
    assert any(
        "FINISH-1" in problem and "finish_order command (root) must not mutate" in problem
        for problem in problems
    )


def test_startup_1_rejects_optional_startup_mutation(workspace):
    path = workspace / "tools" / "identity" / "tool.toml"
    text = path.read_text(encoding="utf-8")
    path.write_text(
        text.replace(
            "mutates = false\nrequires_session = false\nstartup_order = 15",
            "mutates = true\nrequires_session = false\nstartup_order = 15",
            1,
        ),
        encoding="utf-8",
        newline="\n",
    )
    problems = _startup_problems(workspace)
    assert any(
        "STARTUP-1" in problem and "startup_order command brief must not mutate" in problem
        for problem in problems
    )


def test_finish_1_rejects_protocol_manifest_finish_order(workspace):
    protocol = workspace / "tools" / "handbook" / "protocol.toml"
    text = protocol.read_text(encoding="utf-8")
    protocol.write_text(
        text.replace("[[commands]]\n", "[[commands]]\nfinish_order = 60\n", 1),
        encoding="utf-8",
        newline="\n",
    )
    problems = _finish_problems(workspace)
    assert any(
        "FINISH-1" in problem and "only allowed on tool.toml commands" in problem
        for problem in problems
    )
