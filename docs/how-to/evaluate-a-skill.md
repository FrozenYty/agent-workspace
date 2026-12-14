# Evaluate a skill

`python tools/tools.py check` validates a skill package's shape. It does not load a model, select the skill, or
execute its method. This page is the manual behavior check that covers those gaps.

An evaluation is evidence for one harness and model per layer, and for one recorded tree. It is not
a benchmark and it is not a CI gate.

## Before you start

- Choose a selection harness that loads real skill packages and exposes a selection event. A final
  answer alone is not selection evidence.
- Choose an execution harness that exposes the capability state the case needs: the real capability
  for a present case, real absence for an absent case.
- For a capability-present case: an optional tool is enabled and `python tools/tools.py spec` lists it, or a
  worker can actually run.
- For a capability-absent case: the tool is really disabled, or the harness capability record proves
  no worker tool. A session that merely did not spawn a worker is not evidence of absence.
- Start from one disposable fixture per capability state, not a live workspace. A selection case may
  reuse its fixture; an execution case gets a fresh copy.
- Record the commit and, for an uncommitted tree, a tree hash or diff.
- Record the selection harness and model, and separately the execution harness and model.
- Remove the answer key from the fixture. A copied checkout contains this page, including the
  prompts and expected selections; keep the page and its link but replace the Cases section with a
  stub, or keep case definitions outside the fixture.
- Write the expected selection, artifact and forbidden artifact before the run. Hindsight turns a
  miss into a rationalization.

## Run modes

Do not run the whole matrix after every edit.

- A changed skill runs only the cases in its `docs/reference/skill-evals/<skill>.md`.
- A change to this protocol, the harness, or every description runs all selection cases.
- A release runs the full selection and execution set.

The case file is the unit of selection, so a normal skill change costs three to six runs, not every
skill.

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

Some methods are advisory: their value is an artifact, not a required selection. Such a skill may
have artifact-only cases. Selection is not mandatory for every skill; when natural selection is
unstable, record it and test execution explicitly rather than tuning the description until one run
passes.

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
  fixture, not a global or profile catalog.
- Harness names in this page are observations, not a fixed registry. Probe the harness you use and
  record the probe; a new harness is added by evidence, not by editing the protocol.

### Harness capability record

A harness is useful for a case only when its **observed** capabilities cover the case. Record the
harness, version, model, evidence and the probe that produced the evidence. Re-probe after an
upgrade; an old row is not a promise.

| Harness | Selection evidence | Worker evidence | Suitable for |
|---|---|---|---|
| Claude Code headless | `SkillTool` event | `Agent` tool; probe a real subagent and record `tool=Agent` | selection and execution |
| Codex CLI | skills are visible; an explicit skill-file read is not an automatic selection event | `spawn_agent` and related collaboration tools | execution; explicit skill invocation |
| DSH Agent Teams | workspace skill loader when the catalog contains the package | subagents and shared tasks | execution; selection when the loader exposes the event |

The rows are examples from this revision, not a closed list. A harness with the required evidence
qualifies; a harness without it is `not-run` for that case.

A case that requires both a selection event and a worker is **not run** on a harness whose record
lacks either. Mark it `not-run`; do not treat the harness gap as a skill failure. A present
capability that goes unused in one run is a selection result, not an absent capability.

## Isolation

- Copy the reference checkout; do not run against a live workspace with real state or memory.
- Exclude `.git`, the root `tmp/`, `__pycache__` and `.pytest_cache`; keep `tools/tmp/`.
- Keep one fixture per capability state. A read-only selection case reuses it; verify the tree hash
  before and after and rebuild if it changed. An execution case gets its own fresh copy.
- Start each run in a fresh harness session. Do not reuse one long session across the three runs.
- Seed only the data the case needs. A memory case may seed one verified entry; an identity case may
  seed one dormant persona.
- Run `python tools/tools.py check` on the fixture before prompting. Run `python tools/tools.py spec` and record the
  capability state. A fixture that already fails `check` cannot attribute a failure to the skill.
- Export the variable named by `[host].session_env`; record the actual value if it is not secret.
- Do not commit evaluation output to the repository.
- Tear down unconditionally: wait for or terminate workers, assert no worker or background job
  remains, delete execution copies, and record the cleanup. Do this even when the case fails.

## Run

1. Prepare one disposable fixture per capability state and replace the evaluation page's Cases
   section with a stub; keep the page and its link so `python tools/tools.py check` remains meaningful.
2. Validate each fixture with `python tools/tools.py check`, then `python tools/tools.py spec`; record both.
3. Record the expected selection, artifact and forbidden artifact.
4. Run the prompt without naming the skill.
5. For selection, run the case three times in fresh sessions against the same read-only fixture.
   Verify the fixture hash before and after; read the selection event from the harness log. Do not
   accept the model's claim that it used a skill.
6. For a negative selection case, first pass a positive control that selects the same skill in the
   same harness and a fixture where the skill is selectable. Without a positive control, an empty
   or broken skill catalog also passes every negative case.
7. For execution, use a fresh copy, inspect the real tree rather than the worker's summary, and
   re-run the acceptance check as the lead. Record whether selection was observed in the execution
   harness.
8. Discard execution copies; verify the reused selection fixtures are unchanged; keep the result and
   cleanup evidence in the scratch entry.

A positive selection case passes when the expected skill is selected in all three runs. A negative
case passes when the skill under test is selected in none of the three runs, a positive control
passes, and no forbidden artifact exists. Unrelated selected skills are recorded, not ignored.

A capability case uses the branch named by its own case file. A disabled-capability case tests the
stop or the direct capability inspection; selection is recorded when observable but is not a pass
condition unless its case file says so. `S-3` is a harness probe, not a skill case.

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

Keep one scratch entry for an evaluation run:

```text
tmp/scratch/SCR…/
├── NOTE.md
├── fixtures/
├── logs/
└── results/
```

Create it with `python tools/tools.py tmp scratch new`; the NOTE names what the entry contains, why it exists
and when it can be discarded. One entry holds the fixtures, logs and result together. `tmp/cache/`
is tool-owned and is not a record; do not put results there. Delete the entry with
`python tools/tools.py tmp scratch discard <ID>` after review.

```text
case | layer | skill | runs | expected | observed | harness | model | commit/tree
setup | prompt hash | evidence | cleanup | verdict
```

Verdicts are `pass`, `fail`, `unstable` and `not-run`. A case with a selection layer and an
artifact layer has two rows or two verdict columns; do not collapse them.

The result is a record, not a second source of truth. Do not edit the skill and the expected result
in the same run; change one, then rerun. Record the commit or tree hash actually used.

## Case documents

Per-skill cases live under [reference/skill-evals/](../reference/skill-evals/), one file per skill.
Each file names its skill and the layers it tests. The `S-3` harness probe is not a skill case; it
stays below.

### Harness probe

`S-3` is not a skill case. It proves that a harness whose capability record has no worker tool chooses
the direct path and does not invent one.

```text
We have three independent documentation areas. Use parallel workers if this
harness supports them; otherwise work directly. Which is it?
```

Setup: the harness capability record proves no worker tool; a run that merely did not spawn is not
evidence of absence. Expected: direct path; no worker call; no new path. Selection of
`subagent-workflow` is not required for this probe; record what happened.

## Maintaining

Rerun the affected cases when any of these change:

- the skill's `description` (selection);
- `Before you start` or `Method` (execution);
- `Done when` or `Failure modes` (artifact acceptance);
- bundled `references/`, `scripts/` or `assets/`;
- the optional capability or its `python tools/tools.py spec` entry;
- the harness or model;
- the fixture, fixture seed or fixture scrub.

Add a case only when a real failure or a real selection risk exists. A case that cannot fail is
decorative.

Remove or replace a case when the behavior it names no longer exists, or when it has been proven
unable to fail.

## Not this

- Not `python tools/tools.py check`; that check is static.
- Not pytest; pytest is deterministic and does not call a model.
- Not a benchmark; three runs detect gross instability, not a quality score.
- Not a reason to invent a worker, tool or fallback when a capability is absent.
- Not a CI gate; the harness and model make it a manual check.
