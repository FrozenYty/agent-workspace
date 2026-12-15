import re
from pathlib import Path

from tests.support import run_ws

ARCH = Path("docs/reference/architecture.md")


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


def test_missing_tool_readme_is_rejected(workspace):
    (workspace / "tools" / "handbook" / "README.md").unlink()

    result = _check(workspace)

    assert result.returncode == 1
    assert "tools/handbook/README.md: ARCH-2 owner document is missing" in result.stdout


def test_config_tools_order_is_checked(workspace):
    path = workspace / "config.toml"
    text = _move_block(path.read_text(encoding="utf-8"), "[tools.handbook]", "[tools.memory]")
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
