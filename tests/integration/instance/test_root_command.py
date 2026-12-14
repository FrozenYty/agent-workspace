import os
import subprocess


def _run(root, *args):
    wrapper = root / ("workspace.cmd" if os.name == "nt" else "workspace")
    if os.name == "nt":
        command = ["cmd", "/d", "/c", str(wrapper), *args]
    else:
        command = [str(wrapper), *args]
    env = dict(os.environ)
    env.pop("WORKSPACE_SESSION_ID", None)
    return subprocess.run(
        command,
        cwd=root.parent,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )


def test_root_wrapper_runs_from_another_directory(workspace):
    help_result = _run(workspace, "--help")
    assert help_result.returncode == 0, help_result.stdout + help_result.stderr
    assert "root:" in help_result.stdout
    assert str(workspace.resolve()) in help_result.stdout

    check_result = _run(workspace, "check")
    assert check_result.returncode == 0, check_result.stdout + check_result.stderr
    assert "check: 0 problem(s)" in check_result.stdout
    assert list(workspace.rglob("__pycache__")) == []
