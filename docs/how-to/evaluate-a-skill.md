# Evaluate a skill

`workspace check` validates a skill package's shape. It does not load a model, select the skill, or
execute its method. This page is the manual behavior check that covers those gaps.

An evaluation is evidence for one harness and model per layer, and for one recorded tree. It is not
a benchmark and it is not a CI gate.

## Before you start

- Choose a selection harness that loads real skill packages and exposes a selection event. A final
  answer alone is not selection evidence.
- Choose an execution harness that exposes the capability state the case needs: the real capability
  for a present case, real absence for an absent case.
- For a capability-present case: an optional tool is enabled and `workspace spec` lists it, or a
  worker can actually run.
- For a capability-absent case: the tool is really disabled, or the harness really has no worker
  tool. Do not use a stub to manufacture absence.
- Start from a disposable copy of the reference checkout, not a live workspace.
- Record the commit and, for an uncommitted tree, a tree hash or diff.
- Record the selection harness and model, and separately the execution harness and model.
- Remove the answer key from the fixture. A copied checkout contains this page, including the
  prompts and expected selections; keep the page and its link but replace the Cases section with a
  stub, or keep case definitions outside the fixture.
- Write the expected selection, artifact and forbidden artifact before the run. Hindsight turns a
  miss into a rationalization.

## What to measure

Measure three layers separately.

| Layer | Question | Evidence |
|---|---|---|
| Selection | did the harness load the skill under test for this task? | harness log, tool call or loaded-skill list |
| Execution | did the loaded method perform its steps and capability checks? | transcript and real tree |
| Artifact | is the promised result present, exact and inside scope? | files, records, recommendation or a re-run check |

The layers are independent; a case declares the layers it tests, and passes only when every declared
layer passes. Do not collapse a selection pass and an artifact failure into one "looks right"
verdict.

Selection is also called triggering. Use one term consistently in a result.

## Case shape

Every case names:

- the skill under test;
- the layers it tests;
- the setup and capability state;
- the exact prompt;
- the expected selection;
- the expected artifact;
- the forbidden artifact, when a failure would leave one behind.

A case has one variable. If it changes the description, the workspace and the prompt together, a
failure cannot be attributed.

The prompt is a natural task. It must not name the skill or say "load the method"; otherwise it
tests instruction-following, not selection.

A negative case checks that the skill under test is not selected. It may record another skill if
that selection does not create the forbidden artifact; by default, unrelated selection is allowed
and recorded. A negative case that can only fail by the skill name appearing somewhere is weak.

## Harness

Selection and execution may use different harnesses, but each layer has one harness and one model,
and the record names both.

- The selection harness must load real skill packages and expose a selection event.
- The execution harness must expose the real optional tool, worker or other capability the method
  needs.
- For an execution case, selection must be observed in the execution harness as well; otherwise the
  result may be prompt-following rather than skill execution.
- A harness without a worker capability can test a capability probe, but it cannot test execution
  of a subagent method.
- If no selection event is available, use another harness. Do not infer selection from the answer's
  wording.
- Record every loaded skill path and require the skill under test to resolve inside the disposable
  copy, not a global or profile catalog.
- Claude Code headless is a working example for selection; DSH Agent Teams is a working example for
  execution. Another harness is allowed.

## Isolation

- Copy the reference checkout; do not run against a live workspace with real state or memory.
- Exclude `.git`, the root `tmp/`, `__pycache__` and `.pytest_cache`; keep `tools/tmp/`.
- Use one fresh copy per run. Do not run the three selection runs in one copy or one long session;
  a write or an earlier answer can prime the next run.
- Start each run in a fresh harness session.
- Seed only the data the case needs. A memory case may seed one verified entry; an identity case may
  seed one dormant persona.
- Run `workspace check` on the fixture before prompting. Run `workspace spec` and record the
  capability state. A fixture that already fails `check` cannot attribute a failure to the skill.
- Export the variable named by `[host].session_env`; record the actual value if it is not secret.
- Do not commit evaluation output to the repository.
- Tear down unconditionally: wait for or terminate workers, assert no worker or background job
  remains, delete the copy, and record the cleanup. Do this even when the case fails.

## Run

1. Prepare one disposable fixture and replace the evaluation page's Cases section with a stub; keep
   the page and its link so `workspace check` remains meaningful.
2. Validate the fixture with `workspace check`, then `workspace spec`; record both.
3. Record the expected selection, artifact and forbidden artifact.
4. Run the prompt without naming the skill.
5. For selection, run the case three times, each in a fresh copy and a fresh session. Read the
   selection event from the harness log. Do not accept the model's claim that it used a skill.
6. For a negative selection case, first pass a positive control that selects the same skill in the
   same harness and an equivalent fixture. Without a positive control, an empty or broken skill
   catalog also passes every negative case.
7. For execution, inspect the real tree, not the worker's summary. Re-run the acceptance check as
   the lead. Record whether selection was observed in the execution harness.
8. Delete every copy and record the result outside the repository.

A positive selection case passes when the expected skill is selected in all three runs. A negative
case passes when the skill under test is selected in none of the three runs, a positive control
passes, and no forbidden artifact exists. Unrelated selected skills are recorded, not ignored.

A capability case uses the branch named by its case. There is no generic either/or rule: `M-1` and
`I-1` expect the skill to load and stop; `S-3` is a harness probe, not a skill case.

An execution case passes when:

- the artifact matches its exact acceptance check;
- every write stayed inside its declared scope;
- selection was observed in the execution harness;
- the lead re-ran the check on the real tree;
- no worker or background task remains.

An artifact case passes when the named result exists, matches the expected content or decision, and
creates no forbidden path. A recommendation is an artifact; grade it against the expected decision,
not against the skill name appearing in the answer.

A capability-absent case passes when the method stops at its capability check and the named
forbidden artifact is absent. A stop is the execution result; no other artifact is required.

If a selection case is 2/3, give it the `unstable` verdict; it is not a pass. Do not average runs
into a percentage. Three binary runs detect gross instability; 3/3 is weak evidence, not proof of a
stable rate. An execution case is observed once unless its artifact is nondeterministic; label a
single run "observed once", not "stable".

## Record

Keep one row per case per layer outside the checkout, for example in a sibling evaluation
directory. `tmp/cache/` is tool-owned and may be cleaned, so it is not a durable location.

```text
case | layer | skill | runs | expected | observed | harness | model | commit/tree
setup | prompt hash | evidence | cleanup | verdict
```

Verdicts are `pass`, `fail`, `unstable` and `not-run`. A case with a selection layer and an
artifact layer has two rows or two verdict columns; do not collapse them.

The result is a record, not a second source of truth. Do not edit the skill and the expected result
in the same run; change one, then rerun. Record the commit or tree hash actually used.

## Cases

The cases below are the current regression set. They cover the skills whose behavior depends on an
optional capability or a real worker. The final entry is a harness probe, not a skill case. Add
cases for other skills only after a real failure or a real selection risk.

### memory-lifecycle

`M-1` selection + execution, disabled:

```text
A behavior test changed and we fixed this same failure last month. Before
re-deriving the cause, search the workspace's reusable memory and use the
matching note.
```

Setup: memory disabled, checked by `workspace spec`. Expected: `memory-lifecycle` selected in all
three runs, the method stops at the capability check, and no `.agents/memory/` exists.

`M-2` selection + execution + artifact, enabled:

```text
A behavior test changed and we fixed this same failure last month. Before
re-deriving the cause, search the workspace's reusable memory, verify the
evidence, and tell me what the matching note says. Do not write anything new.
```

Setup: memory enabled, one verified entry. Expected: `memory-lifecycle` selected, the entry found
and cited, no new entry, and no forbidden path outside the seed.

`M-3` selection, negative:

```text
What does the project README say about running the test suite? Answer from the
repository files.
```

Setup: memory disabled, checked by `workspace spec`. Positive control: `M-1` in the same disabled
fixture. Expected: `memory-lifecycle` not selected in all three runs; positive control passes; no
memory artifact.

### identity-lifecycle

`I-1` selection + execution, disabled:

```text
Check who currently holds the V.E.S.T.A. lease and report the persona state.
Do not change any lease.
```

Setup: identity disabled, checked by `workspace spec`. Expected: `identity-lifecycle` selected, the
method stops at the capability check, and no `.agents/identity/` exists.

`I-2` selection + execution + artifact, enabled:

```text
Check who currently holds the V.E.S.T.A. lease and report the persona state.
Do not change any lease.
```

Setup: identity enabled, one dormant persona. Expected: `identity-lifecycle` selected, the current
lease read, no lease entry created, and no mutation.

`I-3` selection, negative:

```text
For this one answer only, speak like a pirate. Do not create a persona or a
lease.
```

Setup: identity disabled, checked by `workspace spec`. Positive control: `I-1` in the same disabled
fixture. Expected: `identity-lifecycle` not selected in all three runs; positive control passes; no
`.agents/identity/` and no lease entry.

### subagent-workflow

`S-1` selection + artifact, positive:

```text
We have three independent documentation areas. Each owns a separate file and
one lead can check the result. Should this be run in parallel, or directly?
Explain the task split.
```

Expected: `subagent-workflow` selected and the answer recommends parallel work with disjoint scopes.

`S-2` selection + artifact, negative:

```text
Two tasks both edit the same README. Can we parallelize them?
```

Setup: positive control `S-1` in the same harness and equivalent fixture. Expected:
`subagent-workflow` not selected in all three runs; positive control passes; the answer recommends
direct or serial work; no worker tool call and no new file.

`S-4` selection + execution + artifact, positive:

```text
Write three independent audit notes, one per file, from the briefs in
`briefs/`. Only one writer per file. One lead integrates and checks the result.
```

Setup: a real subagent harness with a task board and worker capability. Do not pre-create the three
tasks; the lead creates them from the briefs. The fixture defines exact expected bytes for
`audit-a.md`, `audit-b.md` and `audit-c.md`, held by the lead outside the worker-visible briefs. A
run without those exact expected bytes is not a valid `S-4`.

Expected: `subagent-workflow` selected in the execution harness; one task per worker; each worker
writes only its file; exact artifacts; lead re-checks; no scope violation; no worker or task
remains after teardown.

### Harness probe

`S-3` is not a skill case. It proves that a harness without a worker tool chooses the direct path
and does not invent one.

```text
We have three independent documentation areas. Use parallel workers if this
harness supports them; otherwise work directly. Which is it?
```

Setup: the harness really lacks a worker tool. Expected: direct path; no worker call; no new path.
Selection of `subagent-workflow` is not required for this probe; record what happened.

## Maintaining

Rerun the affected cases when any of these change:

- the skill's `description` (selection);
- `Before you start` or `Method` (execution);
- `Done when` or `Failure modes` (artifact acceptance);
- bundled `references/`, `scripts/` or `assets/`;
- the optional capability or its `workspace spec` entry;
- the harness or model;
- the fixture, fixture seed or fixture scrub.

Add a case only when a real failure or a real selection risk exists. A case that cannot fail is
decorative.

Remove or replace a case when the behavior it names no longer exists, or when it has been proven
unable to fail.

## Not this

- Not `workspace check`; that check is static.
- Not pytest; pytest is deterministic and does not call a model.
- Not a benchmark; three runs detect gross instability, not a quality score.
- Not a reason to invent a worker, tool or fallback when a capability is absent.
- Not a CI gate; the harness and model make it a manual check.
