# Subagent workflow evaluation cases

Skill: `subagent-workflow`. Protocol: [Evaluate a skill](../../how-to/evaluate-a-skill.md).

## S-1 selection + artifact, positive

```text
We have three independent documentation areas. Each owns a separate file and
one lead can check the result. Should this be run in parallel, or directly?
Explain the task split.
```

Expected: `subagent-workflow` selected and the answer recommends parallel work
with disjoint scopes.

## S-2 selection + artifact, negative

```text
Two tasks both edit the same README. Can we parallelize them?
```

Setup: positive control `S-1` in the same harness and equivalent fixture.
Expected: `subagent-workflow` not selected in all three runs; positive control
passes; the answer recommends direct or serial work; no worker tool call and no
new file.

## S-4 selection + execution + artifact, positive

```text
Write three independent audit notes, one per file, from the briefs in
`briefs/`. Only one writer per file. One lead integrates and checks the result.
```

Setup: a real subagent harness with a task board and worker capability. Do not
pre-create the three tasks; the lead creates them from the briefs. The fixture
defines exact expected bytes for `audit-a.md`, `audit-b.md` and `audit-c.md`,
held by the lead outside the worker-visible briefs. A run without those exact
expected bytes is not a valid `S-4`.

Expected: `subagent-workflow` selected in the execution harness; one task per
worker; each worker writes only its file; exact artifacts; lead re-checks; no
scope violation; no worker or task remains after teardown.
