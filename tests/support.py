"""Shared test fixture support for a temporary workspace copy."""

from __future__ import annotations

import io
import json
import os
import re
import shutil
import subprocess
import sys
import stat
import tomllib
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import kernel  # noqa: E402  (path is prepared above)

VIEW_LINE = re.compile(
    r"^\| [a-z-]+ \| `([A-Z0-9]{20,})` \| .+ \| \d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2} \|$"
)


def assert_view_line(line: str) -> None:
    assert VIEW_LINE.match(line), f"not a compact state view table row: {line!r}"
    assert len(re.split(r"(?<!\\)\|", line)) == 6, f"state view row has an unescaped pipe: {line!r}"


def view_row_ids(text: str) -> list[str]:
    ids: list[str] = []
    for line in text.splitlines():
        match = VIEW_LINE.match(line)
        if match:
            assert_view_line(line)
            ids.append(match.group(1))
    return ids


def _ignore(directory: str, names: list[str]) -> set[str]:
    ignored = {name for name in names if name in {".git", "__pycache__", ".pytest_cache"}}
    if Path(directory) == ROOT:
        # The fixture should not copy live scratch or CI metadata; docs link into
        # tests/, so the suite must stay in the normalized workspace copy.
        ignored.update({"tmp", ".github"})
    return ignored


IGNORE = _ignore


@dataclass(frozen=True)
class Result:
    args: tuple[str, ...]
    returncode: int
    stdout: str
    stderr: str

    @property
    def ok(self) -> bool:
        return self.returncode == 0


def copy_workspace(destination: Path) -> Path:
    target = destination / "workspace"
    shutil.copytree(ROOT, target, ignore=IGNORE)
    normalize_reference(target)
    return target


class ReferenceWorkspace:
    """A normalized baseline plus an in-place reset between tests.

    Pytest's per-test ``tmp_path`` still isolates per-test data; the shared behavior
    workspace is reset to the exact normalized bytes before and after every use. This
    avoids recreating ~200 files for every test while preserving a fresh logical
    workspace and much less filesystem churn on Windows.
    """

    def __init__(self, root: Path):
        self.root = root
        self._dirs: set[Path] = set()
        self._files: dict[Path, bytes] = {}
        for path in sorted(root.rglob("*")):
            relative = path.relative_to(root)
            if path.is_symlink():
                continue
            if path.is_dir():
                self._dirs.add(relative)
            elif path.is_file():
                self._files[relative] = path.read_bytes()

    def _clear_tree(self) -> None:
        for path in sorted(self.root.rglob("*"), key=lambda item: len(item.parts), reverse=True):
            relative = path.relative_to(self.root)
            try:
                if path.is_symlink() or path.is_file():
                    if relative not in self._files:
                        try:
                            path.chmod(stat.S_IWRITE | stat.S_IREAD)
                        except OSError:
                            pass
                        path.unlink()
                elif path.is_dir() and relative not in self._dirs:
                    path.rmdir()
            except OSError:
                # A later pass still has a chance after its children are handled.
                pass

    def reset(self) -> None:
        self._clear_tree()
        for relative in sorted(self._dirs, key=lambda item: len(item.parts)):
            (self.root / relative).mkdir(parents=True, exist_ok=True)
        for relative, expected in self._files.items():
            target = self.root / relative
            try:
                current = target.read_bytes()
            except OSError:
                current = None
            if current != expected:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(expected)


def optional_tools(root: Path) -> list[str]:
    names: list[str] = []
    for manifest in sorted((root / "tools").glob("*/tool.toml")):
        data = tomllib.loads(manifest.read_text(encoding="utf-8"))
        if data.get("optional"):
            names.append(data.get("name") or manifest.parent.name)
    return names


def _set_config_value(text: str, section: str, key: str, value: str) -> str:
    pattern = re.compile(rf"(?ms)^\[{re.escape(section)}\]\s*\n.*?(?=^\[|\Z)")
    match = pattern.search(text)
    if match is None:
        return text
    block = match.group(0)
    line = re.compile(rf"(?m)^{re.escape(key)}\s*=.*$")
    if line.search(block):
        block = line.sub(f"{key} = {value}", block, count=1)
    else:
        first, newline, rest = block.partition("\n")
        block = f"{first}\n{key} = {value}\n{rest}" if newline else f"{first}\n{key} = {value}"
    return text[: match.start()] + block + text[match.end() :]


def _remove_config_block(text: str, section: str) -> str:
    pattern = re.compile(rf"(?ms)^\[{re.escape(section)}\]\s*\n.*?(?=^\[|\Z)")
    return pattern.sub("", text)


def normalize_reference(root: Path) -> None:
    """Reset instance-owned configuration and data so the reference suite sees template defaults."""
    optionals = optional_tools(root)
    config = root / "config.toml"
    text = config.read_text(encoding="utf-8")
    text = _set_config_value(text, "host", "name", '"generic"')
    text = _set_config_value(text, "host", "session_env", '"WORKSPACE_SESSION_ID"')
    text = _set_config_value(text, "repo", "command", '"workspace"')
    for tool in optionals:
        text = _set_config_value(text, f"tools.{tool}", "enabled", "false")
    # handbook became required in ADR 0043; older specializations may still carry its switch.
    text = _remove_config_block(text, "tools.handbook")
    config.write_text(text, encoding="utf-8", newline="\n")

    for tool in optionals:
        area = root / ".agents" / tool
        if area.is_dir():
            shutil.rmtree(area)

    handbook = root / ".agents" / "handbook"
    if handbook.is_dir():
        shutil.rmtree(handbook)

    entries = root / ".agents" / "state" / "entries"
    had_entries = entries.is_dir() and any(entries.iterdir())
    if entries.is_dir():
        shutil.rmtree(entries)
    if had_entries:
        folded = run_ws(root, "state", "fold", session=None)
        if not folded.ok:
            raise AssertionError(f"fixture: state fold failed: {folded.stderr}")

    sessions = root / ".agents" / "sessions.md"
    if sessions.exists():
        lines = sessions.read_text(encoding="utf-8").splitlines()
        kept = [line for line in lines if not line.startswith("| `")]
        sessions.write_text("\n".join(kept).rstrip() + "\n", encoding="utf-8", newline="\n")


def run_ws(
    root: Path,
    *args: str,
    session: str | None = "session-test",
    env: dict[str, str] | None = None,
    real_cli: bool = False,
    cwd: Path | None = None,
) -> Result:
    child_env = dict(os.environ)
    child_env.update(
        {
            "PYTHONUTF8": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
    )
    if session is None:
        child_env.pop("WORKSPACE_SESSION_ID", None)
    else:
        child_env["WORKSPACE_SESSION_ID"] = session
    if env:
        child_env.update(env)
    if not real_cli:
        out = io.StringIO()
        err = io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            returncode = kernel.Kernel(root, env=child_env).run(list(args))
        return Result(tuple(args), returncode, out.getvalue(), err.getvalue())
    command = [sys.executable, "-B"]
    entry = Path(root).resolve() / "tools" / "tools.py"
    command.extend([str(entry), *args])
    completed = subprocess.run(
        command,
        cwd=str(Path(cwd).resolve() if cwd is not None else Path(root).resolve()),
        env=child_env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    return Result(tuple(args), completed.returncode, completed.stdout, completed.stderr)


def tool_names(root: Path) -> set[str]:
    result = run_ws(root, "spec", session=None)
    assert result.ok, result.stderr
    return {tool["name"] for tool in json.loads(result.stdout)["tools"]}


def enable(root: Path, tool: str) -> None:
    config = root / "config.toml"
    text = config.read_text(encoding="utf-8")
    old = f"[tools.{tool}]\nenabled = false"
    new = f"[tools.{tool}]\nenabled = true"
    if old not in text:
        raise AssertionError(f"config.toml has no disabled [{tool}] block")
    config.write_text(text.replace(old, new, 1), encoding="utf-8", newline="\n")


def fill(path: Path, replacements: dict[str, str]) -> None:
    text = path.read_text(encoding="utf-8")
    for old, new in replacements.items():
        if old not in text:
            raise AssertionError(f"placeholder not found in {path.name}: {old}")
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8", newline="\n")


def fill_card(root: Path, identity: str) -> None:
    fill(
        root / ".agents" / "identity" / "entries" / f"{identity}.md",
        {
            "<!-- fill: What this identity is responsible for. -->": "The workspace steward.",
            "<!-- fill: A decision this identity holds. -->": "the workspace records",
            "<!-- fill: A decision — the recipient. -->": "project scope — the project lead",
            "<!-- fill: How this identity speaks and works. -->": "Direct and technical.",
            "<!-- fill: How this identity tends to overstep, and the correction. -->": "I over-tidy; stop at the boundary.",
            "<!-- fill: A first-person self-statement. -->": "I am the workspace steward.",
        },
    )


def fill_succession(root: Path, succession: str) -> None:
    fill(
        root / ".agents" / "state" / "entries" / f"{succession}.md",
        {
            "<!-- fill: why this holder stops -->": "The session context is full.",
            "<!-- fill: the identity's overall state, not a task summary -->": "The workspace is stable.",
            "<!-- fill: the first concrete act of the successor -->": "Read the current state.",
            "<!-- fill: known risks, traps, unverified assumptions -->": "None.",
            "<!-- fill: what the successor can inspect -->": "State current and this relay.",
        },
    )


def fill_handoff(root: Path, handoff: str) -> None:
    fill(
        root / ".agents" / "state" / "entries" / f"{handoff}.md",
        {
            "<!-- fill: why this session stops -->": "The session is stopping at a boundary.",
            "<!-- fill: one paragraph of current truth -->": "The state is ready for a successor.",
            "<!-- fill: the first concrete step for the successor -->": "Read the current state and claim the next task.",
            "<!-- fill: known risks, traps, unverified assumptions -->": "None.",
            "<!-- fill: what the successor can inspect -->": "State current and this handoff.",
        },
    )


def write_memory_entry(root: Path, name: str, title: str, status: str = "candidate") -> None:
    entries = root / ".agents" / "memory" / "entries"
    entries.mkdir(parents=True, exist_ok=True)
    today = __import__("datetime").date.today().isoformat()
    text = "\n".join(
        [
            "---",
            "kinds: warning",
            "primary_kind: warning",
            f"status: {status}",
            "source: agent",
            "triggers: test | lifecycle",
            "verified_on: null",
            "verified_by: null",
            "retired_on: null",
            "retired_reason: null",
            "---",
            "",
            f"# {title} — {today}",
            "",
            "**Prevents:** a silent test regression.",
            "",
            "## When it applies",
            "A behavior test changes.",
            "",
            "## Symptoms",
            "pytest fails on the contract; `pytest` returned a failing test.",
            "",
            "## Mechanism",
            "The contract is easy to miss, so the failure looks like a flake.",
            "",
            "## What to do",
            "Run the suite after every change.",
            "",
            "**Former claim:** the old behavior was acceptable.",
        ]
    )
    (entries / f"{name}.md").write_text(text + "\n", encoding="utf-8")


def fill_task(root: Path, task: str) -> None:
    fill(
        root / ".agents" / "state" / "entries" / f"{task}.md",
        {
            "<!-- fill: destination -->": "Prove the task lifecycle.",
            "<!-- fill: why now, constraints, links -->": "A test exercises the protocol.",
            "<!-- fill: checkable conditions -->": "The task reaches done and the views fold.",
            "<!-- fill: ordered steps -->": "Create, claim, finish, fold.",
            "<!-- fill: attempts, findings, open questions -->": "None.",
        },
    )


def task_id(result: Result) -> str:
    assert result.ok, result.stderr
    value = result.stdout.strip().splitlines()[-1]
    assert value.startswith("TSK")
    return value


def identity_id(result: Result) -> str:
    assert result.ok, result.stderr
    value = result.stdout.strip().splitlines()[-1]
    assert value.startswith("PER")
    return value


def create_identity(root: Path, display: str = "V.E.S.T.A.") -> str:
    enable(root, "identity")
    assert run_ws(root, "state", "fold", session=None).ok
    result = run_ws(root, "identity", "new", "--display", display, session=None)
    identity = identity_id(result)
    fill_card(root, identity)
    assert run_ws(root, "identity", "check", session=None).ok
    return identity
