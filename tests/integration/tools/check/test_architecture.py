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
