from pathlib import Path

from tests.support import run_ws


def write_tool(root: Path, name: str, body: str) -> None:
    directory = root / "tools" / name
    directory.mkdir(parents=True)
    (directory / "tool.toml").write_text(
        "\n".join(
            [
                "schema = 1",
                f'name = "{name}"',
                'summary = "A test tool."',
                f'entry = "{name}.py"',
                'protocol = "none"',
                "",
                "[[commands]]",
                "path = []",
                'summary = "Do nothing."',
                "mutates = false",
                "requires_session = false",
                "",
            ]
        ),
        encoding="utf-8",
    )
    (directory / f"{name}.py").write_text(body, encoding="utf-8")


def test_one_broken_tool_does_not_hide_another(workspace):
    write_tool(
        workspace,
        "broken",
        "\n".join(
            [
                "import lib",
                "",
                "HANDLERS = {(): lambda ctx, argv: 0}",
                "",
                "def check(ctx):",
                '    raise lib.WorkspaceError("deliberate check failure")',
                "",
            ]
        ),
    )
    write_tool(
        workspace,
        "noisy",
        "\n".join(
            [
                "HANDLERS = {(): lambda ctx, argv: 0}",
                "",
                "def check(ctx):",
                '    return ["noisy: deliberate problem"]',
                "",
            ]
        ),
    )

    result = run_ws(workspace, "check", session=None)

    assert result.returncode == 1
    assert "CHECK-1" in result.stdout
    assert "broken" in result.stdout
    assert "noisy: deliberate problem" in result.stdout
