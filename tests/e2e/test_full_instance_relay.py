"""The first end-to-end journey: a full instance relays one task.

The fixture enables the remaining optional tools (identity and memory) to exercise the whole
stack; handbook is required and starts empty. The template default remains off for the optional
tools and this is not a recommendation. Setup follows the manual specialization path and each
optional owner README's Enablement steps. No model, network or live workspace is involved; the
session binding uses a custom environment variable to prove the instance's own host facts.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.support import (
    fill_card,
    identity_id,
    run_ws,
    task_id,
    write_memory_entry,
)

SESSION_A = "session-a"
SESSION_B = "session-b"
SESSION_ENV = "E2E_SESSION_ID"
SESSIONS = (SESSION_A, SESSION_B)
EXPECTED_TOOLS = ["host", "check", "handbook", "state", "tmp", "update", "identity", "memory"]
TASK_TITLE = "Relay the first e2e task"
HANDBOOK_TITLE = "Relay policy"
HANDBOOK_KEY = "relay"
MEMORY_ENTRY = "relay-check"


def _run(workspace: Path, *args: str, session: str | None = None):
    env = {SESSION_ENV: session} if session else None
    return run_ws(workspace, *args, session=None, env=env)


def _ok(result, label: str):
    assert result.ok, (
        f"{label} failed: {' '.join(result.args)}\n"
        f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}"
    )
    return result


def _last_id(result, prefix: str) -> str:
    value = result.stdout.strip().splitlines()[-1]
    assert value.startswith(prefix), f"expected {prefix} id, got {value!r}"
    return value


def _fill(path: Path, replacements: dict[str, str]) -> None:
    text = path.read_text(encoding="utf-8")
    for placeholder, value in replacements.items():
        assert placeholder in text, f"{path}: missing {placeholder}"
        text = text.replace(placeholder, value)
    path.write_text(text, encoding="utf-8", newline="\n")


def _frontmatter(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n")
    fields: dict[str, str] = {}
    for line in text.split("---\n", 2)[1].splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            fields[key.strip()] = value.strip()
    return fields


def _spec_names(workspace: Path) -> list[str]:
    result = _ok(_run(workspace, "spec"), "spec")
    return [tool["name"] for tool in json.loads(result.stdout)["tools"]]


def _specialize(workspace: Path) -> None:
    """Run the manual specialization path for a fully enabled instance."""
    assert not (workspace / ".agents" / "handbook").exists()
    assert not (workspace / ".agents" / "identity").exists()
    assert not (workspace / ".agents" / "memory").exists()
    _ok(_run(workspace, "check"), "baseline check")
    assert _spec_names(workspace) == ["host", "check", "handbook", "state", "tmp", "update"]
    empty_handbook = _ok(_run(workspace, "handbook", "list"), "empty handbook list")
    assert "routes: 0" in empty_handbook.stdout

    config = workspace / "config.toml"
    text = config.read_text(encoding="utf-8")
    replacements = {
        'name = "generic"': 'name = "e2e relay"',
        'session_env = "WORKSPACE_SESSION_ID"': f'session_env = "{SESSION_ENV}"',
        "[tools.identity]\nenabled = false": "[tools.identity]\nenabled = true",
        "[tools.memory]\nenabled = false": "[tools.memory]\nenabled = true",
    }
    for old, new in replacements.items():
        assert old in text, f"config.toml: missing {old!r}"
        text = text.replace(old, new, 1)
    config.write_text(text, encoding="utf-8", newline="\n")

    handbook_check = _ok(_run(workspace, "handbook", "check"), "empty handbook check")
    assert handbook_check.stdout == "handbook check: 0 problem(s)\n"
    _ok(_run(workspace, "state", "fold"), "state fold")
    _ok(_run(workspace, "identity", "fold"), "identity fold")
    state_check = _ok(_run(workspace, "state", "check"), "state check")
    assert state_check.stdout.splitlines()[-2:] == [
        "unverified this run: HIST-1 append-only, HIST-2 no deletion, HIST-3 no renaming "
        "(git history is the evidence)",
        "state check: 0 problem(s)",
    ]
    _ok(_run(workspace, "identity", "check"), "identity check")
    _ok(_run(workspace, "memory", "index"), "memory index")
    _ok(_run(workspace, "memory", "check"), "memory check")

    host = _ok(_run(workspace, "host", "check", session=SESSION_A), "host check")
    session_row = next(line for line in host.stdout.splitlines() if "session.id" in line)
    assert "ok" in session_row and SESSION_A in session_row
    assert _spec_names(workspace) == EXPECTED_TOOLS
    _ok(_run(workspace, "check"), "check after setup")


def _session_a(workspace: Path) -> tuple[str, str, str, str]:
    """Session A creates and hands off one task, role, memory claim and handoff."""
    _ok(_run(workspace, "state", "read"), "state read empty")
    entries = workspace / ".agents" / "state" / "entries"

    created = _ok(
        _run(workspace, "state", "task", "new", "--title", TASK_TITLE, session=SESSION_A),
        "task new",
    )
    task = task_id(created)
    _fill(
        entries / f"{task}.md",
        {
            "<!-- fill: destination -->": "Carry one task through a two-session relay and finish it.",
            "<!-- fill: why now, constraints, links -->": (
                "A fully enabled instance needs one complete journey through state, handbook, "
                "identity and memory."
            ),
            "<!-- fill: checkable conditions -->": (
                "The successor holds the persona and task, the handoff is acknowledged and retired, "
                "and check exits 0."
            ),
            "<!-- fill: ordered steps -->": (
                "Create and claim the task; write the policy and evidence; establish the persona; "
                "write the handoff; offer the role; let the successor accept."
            ),
            "<!-- fill: attempts, findings, open questions -->": (
                "No findings yet; the successor records the finish evidence."
            ),
        },
    )
    _ok(_run(workspace, "state", "task", "claim", task, session=SESSION_A), "task claim")
    assert _frontmatter(entries / f"{task}.md")["claimed_by"] == SESSION_A

    created_handbook = _ok(
        _run(
            workspace,
            "handbook",
            "new",
            "--title",
            HANDBOOK_TITLE,
            "--key",
            HANDBOOK_KEY,
            "--when",
            "Before relaying a task to another session.",
            session=SESSION_A,
        ),
        "handbook new",
    )
    handbook_entries = workspace / ".agents" / "handbook" / "entries"
    page_id = next(path.name for path in handbook_entries.iterdir() if path.is_dir())
    assert created_handbook.stdout == f"handbook: created .agents/handbook/entries/{page_id}\n"
    page = handbook_entries / page_id / "page.md"
    body = page.read_text(encoding="utf-8").rstrip("\n")
    page.write_text(
        body + "\n\nRelay a task only after the handoff answers the four successor questions.\n",
        encoding="utf-8",
        newline="\n",
    )
    _ok(_run(workspace, "handbook", "index"), "handbook index A")
    _ok(_run(workspace, "handbook", "check"), "handbook check A")

    write_memory_entry(
        workspace,
        MEMORY_ENTRY,
        "Relay checks before a handoff",
    )
    _ok(_run(workspace, "memory", "index"), "memory index A1")
    _ok(_run(workspace, "memory", "verify", MEMORY_ENTRY, session=SESSION_A), "memory verify")
    search_a = _ok(
        _run(workspace, "memory", "search", "silent", session=SESSION_A),
        "memory search A",
    )
    assert MEMORY_ENTRY in search_a.stdout
    _ok(
        _run(
            workspace,
            "memory",
            "use",
            MEMORY_ENTRY,
            "--decision",
            "Apply the relay check before handing off",
            "--evidence",
            "e2e relay -> check passes",
            session=SESSION_A,
        ),
        "memory use A",
    )

    created = _ok(
        _run(workspace, "identity", "new", "--display", "E2E Steward", session=SESSION_A),
        "identity new",
    )
    identity = identity_id(created)
    fill_card(workspace, identity)
    _ok(_run(workspace, "identity", "check"), "identity check after card")
    assumed = _ok(
        _run(workspace, "identity", "assume", identity, session=SESSION_A), "identity assume A"
    )
    tenure = assumed.stdout.strip()
    assert tenure.startswith("TEN")
    brief_a = _ok(_run(workspace, "identity", "brief", session=SESSION_A), "identity brief A")
    assert "# E2E Steward" in brief_a.stdout
    assert "You are the current holder of this role." in brief_a.stdout
    assert "## Voice" in brief_a.stdout

    created = _ok(
        _run(
            workspace,
            "state",
            "handoff",
            "new",
            "--title",
            "Relay the task",
            session=SESSION_A,
        ),
        "handoff new",
    )
    handoff = _last_id(created, "HND")
    _fill(
        entries / f"{handoff}.md",
        {
            "<!-- fill: why this session stops -->": "The first session has finished its half of the relay.",
            "<!-- fill: one paragraph of current truth -->": (
                "The task is claimed by session-a and the handoff is the source for the next steps. "
                "The role offer is open, and the memory entry is verified."
            ),
            "<!-- fill: the first concrete step for the successor -->": (
                "Acknowledge this handoff, accept the role offer, adopt "
                "the task, search memory before using it, finish the task, retire the handoff, and "
                "run check."
            ),
            "<!-- fill: known risks, traps, unverified assumptions -->": (
                "The task must be adopted before finishing; the memory entry needs a search before "
                "its use, and the role offer must be accepted before holding the persona."
            ),
            "<!-- fill: what the successor can inspect -->": (
                "State current and history, the task and handoff records, the role offer, the "
                "identity views and the memory index, uses and recall checklist."
            ),
        },
    )
    offered = _ok(
        _run(
            workspace,
            "identity",
            "offer",
            identity,
            "--handoff",
            handoff,
            session=SESSION_A,
        ),
        "identity offer A",
    )
    assert offered.stdout.strip() == tenure
    offered_brief = _ok(
        _run(workspace, "identity", "brief", session=SESSION_A), "identity brief A offered"
    )
    assert "state: offered" in offered_brief.stdout
    assert handoff in offered_brief.stdout
    assert f"tenure: {tenure}" in offered_brief.stdout
    assert f"open offer: from {SESSION_A}, handoff {handoff}" in offered_brief.stdout

    _ok(_run(workspace, "state", "fold"), "state fold A")
    _ok(_run(workspace, "identity", "fold"), "identity fold A")
    _ok(_run(workspace, "memory", "index"), "memory index A2")
    _ok(_run(workspace, "handbook", "index"), "handbook index A2")
    _ok(_run(workspace, "state", "check"), "state check A")
    _ok(_run(workspace, "identity", "check"), "identity check A")
    _ok(_run(workspace, "handbook", "check"), "handbook check A2")
    _ok(_run(workspace, "memory", "check"), "memory check A")
    _ok(_run(workspace, "check"), "check after session A")

    current = _ok(_run(workspace, "state", "read", "current"), "state current A")
    assert task in current.stdout and handoff in current.stdout
    assert _frontmatter(entries / f"{handoff}.md")["state"] == "pending"
    identity_current = _ok(_run(workspace, "identity", "read", "current"), "identity current A")
    assert "Active: 1" in identity_current.stdout
    assert "Open offers: 1" in identity_current.stdout
    assert f"`{tenure}`" in identity_current.stdout
    return task, handoff, identity, tenure


def _session_b(workspace: Path, task: str, handoff: str, identity: str, tenure: str) -> None:
    """Session B acknowledges the handoff, takes over persona and task, and finishes."""
    entries = workspace / ".agents" / "state" / "entries"
    current = _ok(_run(workspace, "state", "read", "current"), "state current B")
    assert task in current.stdout and handoff in current.stdout
    handoff_text = (
        workspace / ".agents" / "state" / "entries" / f"{handoff}.md"
    ).read_text(encoding="utf-8")
    for heading in ("Why now", "Where it stands", "Next", "Will bite", "Evidence"):
        assert f"## {heading}" in handoff_text
    assert "<!-- fill:" not in handoff_text

    _ok(
        _run(workspace, "state", "handoff", "acknowledge", handoff, session=SESSION_B),
        "handoff acknowledge B",
    )
    assert _frontmatter(entries / f"{handoff}.md")["state"] == "acknowledged"
    assert _frontmatter(entries / f"{task}.md")["claimed_by"] == SESSION_A
    current = _ok(_run(workspace, "state", "read", "current"), "state current after ack")
    assert task in current.stdout and handoff in current.stdout
    accepted = _ok(
        _run(
            workspace,
            "identity",
            "accept",
            identity,
            "--synthesis",
            "I take the relay and will finish the task.",
            session=SESSION_B,
        ),
        "identity accept B",
    )
    assert accepted.stdout.strip() == tenure
    brief_b = _ok(_run(workspace, "identity", "brief", session=SESSION_B), "identity brief B")
    assert "# E2E Steward" in brief_b.stdout
    assert f"handoff: {handoff}" in brief_b.stdout
    assert f"tenure: {tenure}" in brief_b.stdout
    brief_a = _ok(_run(workspace, "identity", "brief", session=SESSION_A), "identity brief A after accept")
    assert "state: anonymous" in brief_a.stdout
    assert "# E2E Steward" not in brief_a.stdout
    _ok(
        _run(
            workspace,
            "state",
            "task",
            "adopt",
            task,
            "--reason",
            "Accept the relay handoff",
            session=SESSION_B,
        ),
        "task adopt B",
    )
    _ok(_run(workspace, "memory", "search", "silent", session=SESSION_B), "memory search B")
    _ok(
        _run(
            workspace,
            "memory",
            "use",
            MEMORY_ENTRY,
            "--decision",
            "Apply the relay check after adoption",
            "--evidence",
            "e2e relay -> check passes",
            session=SESSION_B,
        ),
        "memory use B",
    )
    _ok(
        _run(
            workspace,
            "state",
            "task",
            "finish",
            task,
            "--checked",
            "python tools/tools.py check -> 0 problems",
            session=SESSION_B,
        ),
        "task finish B",
    )
    _ok(
        _run(
            workspace,
            "state",
            "handoff",
            "retire",
            handoff,
            "--reason",
            "task finished; relay complete",
            session=SESSION_B,
        ),
        "handoff retire B",
    )

    _ok(_run(workspace, "state", "fold"), "state fold B")
    _ok(_run(workspace, "identity", "fold"), "identity fold B")
    _ok(_run(workspace, "memory", "index"), "memory index B")
    _ok(_run(workspace, "handbook", "index"), "handbook index B")
    _ok(_run(workspace, "state", "check"), "state check B")
    _ok(_run(workspace, "identity", "check"), "identity check B")
    _ok(_run(workspace, "handbook", "check"), "handbook check B")
    _ok(_run(workspace, "memory", "check"), "memory check B")
    _ok(_run(workspace, "check"), "final check")


@pytest.mark.slow
def test_fully_enabled_instance_relays_one_task_across_sessions(workspace):
    _specialize(workspace)
    task, handoff, identity, tenure = _session_a(workspace)
    _session_b(workspace, task, handoff, identity, tenure)

    entries = workspace / ".agents" / "state" / "entries"
    task_fields = _frontmatter(entries / f"{task}.md")
    handoff_fields = _frontmatter(entries / f"{handoff}.md")
    assert task_fields["progress"] == "done"
    assert task_fields["claimed_by"] == "null"
    assert task_fields["resolved_at"] != "null"
    assert handoff_fields["state"] == "retired"
    assert handoff_fields["resolved_at"] != "null"
    assert handoff_fields["written_by"] == SESSION_A
    assert "claimed_by" not in handoff_fields
    assert "task" not in handoff_fields
    handoff_text = (entries / f"{handoff}.md").read_text(encoding="utf-8")
    assert f"[{SESSION_B}] acknowledge" in handoff_text
    assert f"[{SESSION_B}] retire: task finished; relay complete" in handoff_text
    current = _ok(_run(workspace, "state", "read", "current"), "final state current")
    assert task not in current.stdout and handoff not in current.stdout
    history = _ok(_run(workspace, "state", "read", "history"), "final state history")
    task_line = next(line for line in history.stdout.splitlines() if task in line)
    handoff_line = next(line for line in history.stdout.splitlines() if handoff in line)
    assert task_line.startswith("| done |")
    assert handoff_line.startswith("| retired |")
    assert "retired by" not in handoff_line
    history_headings = [
        line[3:] for line in history.stdout.splitlines() if line.startswith("## ") and line != "## Counts"
    ]
    assert history_headings == ["Handoffs", "Tasks"]
    count_labels = [
        line[2:].split(":", 1)[0]
        for line in history.stdout.splitlines()
        if line.startswith("- Handoffs:") or line.startswith("- Tasks:")
    ]
    assert count_labels == ["Handoffs", "Tasks"]

    identity_current = _ok(_run(workspace, "identity", "read", "current"), "final identity current")
    assert f"session-b" in identity_current.stdout
    identity_list = _ok(_run(workspace, "identity", "list"), "final identity list")
    assert "E2E Steward" in identity_list.stdout
    identity_history = _ok(
        _run(workspace, "identity", "history", identity), "final identity history"
    )
    assert SESSION_A in identity_history.stdout and SESSION_B in identity_history.stdout
    assert identity_history.stdout.count(tenure) == 3
    tenure_files = list((workspace / ".agents" / "identity" / "tenures").glob("*.md"))
    assert [path.stem for path in tenure_files] == [tenure]

    memory_list = _ok(_run(workspace, "memory", "list"), "final memory list")
    assert MEMORY_ENTRY in memory_list.stdout
    uses = (workspace / ".agents" / "memory" / "uses.md").read_text(encoding="utf-8")
    assert SESSION_A in uses and SESSION_B in uses
    assert uses.count(MEMORY_ENTRY) == 2
    for session in SESSIONS:
        recall = workspace / ".agents" / "memory" / "recalls" / f"{session}.md"
        assert recall.is_file()
        text = recall.read_text(encoding="utf-8")
        assert MEMORY_ENTRY in text and "- [x]" in text
    _ok(_run(workspace, "memory", "check"), "final memory check")

    handbook_list = _ok(_run(workspace, "handbook", "list"), "final handbook list")
    assert HANDBOOK_KEY in handbook_list.stdout and HANDBOOK_TITLE in handbook_list.stdout
    routes = (workspace / ".agents" / "handbook" / "routes.md").read_text(encoding="utf-8")
    assert HANDBOOK_KEY in routes
    _ok(_run(workspace, "handbook", "check"), "final handbook check")

    sessions = (workspace / ".agents" / "sessions.md").read_text(encoding="utf-8")
    assert SESSION_A in sessions and SESSION_B in sessions
    host = _ok(_run(workspace, "host", "check", session=SESSION_B), "final host check")
    session_row = next(line for line in host.stdout.splitlines() if "session.id" in line)
    assert "ok" in session_row and SESSION_B in session_row
    assert _spec_names(workspace) == EXPECTED_TOOLS
    _ok(_run(workspace, "check"), "final invariant check")
