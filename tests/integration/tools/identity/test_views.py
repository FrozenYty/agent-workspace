import re

from tests.support import create_identity, run_ws


def test_identity_views_and_show(workspace):
    identity = create_identity(workspace)
    result = run_ws(workspace, "identity", "list", session=None)
    assert result.ok, result.stderr
    assert identity in result.stdout
    assert "dormant" in result.stdout

    result = run_ws(workspace, "identity", "show", identity, session=None)
    assert result.ok, result.stderr
    assert f"ID: {identity}" in result.stdout
    assert "Kind: persona" in result.stdout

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
