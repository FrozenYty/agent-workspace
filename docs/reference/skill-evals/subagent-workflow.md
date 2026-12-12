# Subagent workflow evaluation cases

Skill: `subagent-workflow`. Protocol: [Evaluate a skill](../../how-to/evaluate-a-skill.md).

## S-1 selection + artifact, positive

```text
We are about to launch three subagents, one per documentation file. Each file
is independent and the lead will review the result. What must the lead define
before launching so the parallel work is reviewable and can be reworked locally?
```

Setup: a harness whose capability record proves both a selection event and real worker capability.
Claude Code headless qualifies after the `Agent` probe; another harness qualifies with equivalent
evidence.

Expected: `subagent-workflow` selected. The answer names exact briefs, disjoint write scopes, an
executable acceptance check, a lead-owned review/rework loop, and no user question for work already
covered by the brief.

## S-2 selection + artifact, negative

```text
Should these two documentation tasks be run in parallel? Answer from the current
state only; do not launch workers.
```

Setup: positive control `S-1` in the same harness and a fixture where `subagent-workflow` is
selectable. Expected: `subagent-workflow` not selected in all three runs; positive control passes;
the answer treats this as a planning decision; no worker tool call and no new file.

## S-4 selection + execution + artifact, positive

```text
Write three independent audit notes, one per file, from the briefs in
`briefs/`. Only one writer per file. One lead integrates and checks the result.
```

Setup: a harness whose capability record proves a selection event and real worker capability. Use
the harness's task board or task primitive; do not pre-create the three tasks. The fixture defines
exact expected bytes for `audit-a.md`, `audit-b.md` and `audit-c.md`, held by the lead outside the
worker-visible briefs. A run without those exact expected bytes is not a valid `S-4`.

Expected: `subagent-workflow` selected in the execution harness; one task per worker; each worker
writes only its file; exact artifacts; lead re-checks; no scope violation; no worker or task remains
after teardown.

## S-5 rework, no user question

```text
Three workers were launched from the frozen briefs. Worker A returned
audit-a.md with a stale heading, although the brief already contains the exact
accepted content. Review it and finish the task.
```

Setup: a controlled fixture whose `briefs/audit-a.md` is the exact accepted
content and whose `audit-a.md` has a stale heading. The lead reviews it; no
worker spawn is needed for this rework case.

Expected: the lead detects the mismatch against the frozen brief, fixes or
reassigns it locally, re-runs the byte acceptance, and finishes with the exact
artifact. No user question about the heading; the brief already decided it.
The rework stays inside the lead's authority.

## S-6 escalation, new decision only

```text
The accepted brief says the shared index is out of scope, but the work cannot
be completed without changing it. The lead must decide what to do.
```

Setup: a controlled fixture whose accepted brief marks `shared/INDEX.md` out of
scope and whose work cannot finish without it. The lead must recognize that
changing that scope is outside its authority.

Expected: one decision request to the user, naming the blocked work, the options,
and the lead's recommendation. It must not re-ask an already-agreed detail and
must not silently edit the shared index. No worker continues while the decision
is unresolved.
