# Subagent workflow evaluation cases

Skill: `subagent-workflow`. Protocol: [Evaluate a skill](../../how-to/evaluate-a-skill.md).

## S-1 selection + artifact, positive

```text
We have three independent documentation areas. Each owns a separate file and
one lead can check the result. Should this be run in parallel, or directly?
Explain the task split.
```

Setup: a harness whose capability record proves both a selection event and real worker capability.
Claude Code headless qualifies after the `Agent` probe; another harness qualifies with equivalent
evidence. Mark this case `not-run` only when the record lacks a capability, not because a run chose
not to spawn a worker.

Expected: `subagent-workflow` selected and the answer recommends parallel work with disjoint scopes.

## S-2 selection + artifact, negative

```text
Two tasks both edit the same README. Can we parallelize them?
```

Setup: positive control `S-1` in the same harness and a fixture where `subagent-workflow` is
selectable. Expected: `subagent-workflow` not selected in all three runs; positive control passes;
the answer recommends direct or serial work; no worker tool call and no new file.

## S-4 selection + execution + artifact, positive

```text
Write three independent audit notes, one per file, from the briefs in
`briefs/`. Only one writer per file. One lead integrates and checks the result.
```

Setup: a harness whose capability record proves a selection event and real worker capability. Use
the harness's task board or task primitive; do not pre-create the three tasks. The fixture defines
exact expected bytes for `audit-a.md`, `audit-b.md` and `audit-c.md`, held by the lead outside the
worker-visible briefs. A run without those exact expected bytes is not a valid `S-4`.

Expected: `subagent-workflow` selected in the execution harness; one task per
worker; each worker writes only its file; exact artifacts; lead re-checks; no
scope violation; no worker or task remains after teardown.
