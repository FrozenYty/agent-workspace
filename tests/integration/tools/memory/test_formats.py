from datetime import date

from tests.support import enable, run_ws


def _write_legacy(root) -> None:
    entries = root / ".agents" / "memory" / "entries"
    entries.mkdir(parents=True, exist_ok=True)
    today = date.today().isoformat()
    text = "\n".join(
        [
            "---",
            "kinds: warning",
            "status: candidate",
            "source: agent",
            "triggers: legacy | plain labels",
            "verified_on: null",
            "verified_by: null",
            "retired_on: null",
            "retired_reason: null",
            "---",
            "",
            f"# Legacy plain labels — {today}",
            "",
            "**Prevents:** a legacy entry stops parsing.",
            "**When:** an old entry is read.",
            "**Why:** plain labels were the first shape.",
            "**Do:** keep reading them.",
            "Former claim: the old shape was required.",
            "",
            "Evidence: legacy plain evidence -> passed",
        ]
    )
    (entries / "legacy-plain-labels.md").write_text(text + "\n", encoding="utf-8")


def test_legacy_plain_labels_still_parse(workspace):
    enable(workspace, "memory")
    assert run_ws(workspace, "memory", "index", session=None).ok
    _write_legacy(workspace)
    assert run_ws(workspace, "memory", "index", session=None).ok

    result = run_ws(workspace, "memory", "check", session=None)
    assert result.ok, result.stdout + result.stderr

    assert run_ws(workspace, "memory", "verify", "legacy-plain-labels", session="session-a").ok
    assert run_ws(workspace, "memory", "revise", "legacy-plain-labels", session="session-a").ok
    result = run_ws(workspace, "memory", "check", session=None)
    assert result.ok, result.stdout + result.stderr
