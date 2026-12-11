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
    assert "## Counts" in run_ws(workspace, "identity", "read", "current", session=None).stdout
    assert "All lease transfers." in run_ws(
        workspace, "identity", "read", "history", "--all", session=None
    ).stdout
    assert "Window: last 1 days." in run_ws(
        workspace, "identity", "read", "history", "--days", "1", session=None
    ).stdout
    assert "no lease entries" in run_ws(workspace, "identity", "history", identity, session=None).stdout
    assert run_ws(workspace, "identity", "check", session=None).ok
