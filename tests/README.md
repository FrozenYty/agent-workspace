# tests — reference behavior suite

This directory is the development-time behavior suite for the reference implementation. It is not a
tool, is not discovered by the kernel, and is not part of configuring a working workspace. A
configured workspace can run it against a normalized temporary copy; see
[ADR 0036](../docs/decisions/0036-pytest-runs-on-a-normalized-reference-copy.md) for the
normalized-copy rule and
[ADR 0045](../docs/decisions/0045-inject-the-workspace-root-and-run-tests-in-process.md) for
root-bound, in-process execution. CLI output is part of the tested interface: the
[tool output contract](../docs/reference/output-contract.md) is normative, and exact-output
tests assert its stream, exit and line-shape properties.

## The two gates

```text
python tools/tools.py check   the current checkout; local; no pytest dependency
python -B -m pytest -q -n 8
                              reference behavior in normalized temporary copies
```

`check` verifies structure and contracts for the current checkout, including its instance-owned
configuration, records and optional areas. `pytest` verifies what the root-bound kernel does in a
reference tree: the fixture builds one normalized temporary baseline per pytest worker, then
resets that baseline before and after every test. Tools, tests, docs and skills remain as
checked out. The fixture never writes to the real workspace.

A configured workspace can run both. A pytest failure points at reference tools, tests, docs,
skills or the fixture rather than at the instance's configuration or records; use `check` for the
current instance.

The full parallel run takes tens of seconds on the implementation host; the baseline before
[ADR 0045](../docs/decisions/0045-inject-the-workspace-root-and-run-tests-in-process.md) took
about six minutes for the smaller suite. `-n` is optional: a serial `pytest` run gives the same
results and is useful when debugging one failure. On the implementation host the current run
(382 passed, 1 skipped) took 32.24 s in a warm run; the coverage run took 33.12 s at
87.56% total coverage. Earlier in-process release runs were 37.88–42.09 s warm after
larger fixture rebuilds; a cold first run can be longer. On a 32-thread host `-n auto`
oversubscribed and was slower; `-n 8` is the local recommendation. CI uses `-n auto` for its
smaller runners.

## Test runtime: one kernel, in-process by default

`tests/support.py` is the test adapter. It imports the root-bound `Kernel`, creates a normalized
temporary workspace, and exposes the existing `Result` shape:

```python
from tests.support import run_ws

def test_state_read(workspace):
    result = run_ws(workspace, "state", "read", session=None)
    assert result.ok

def test_real_entry_version():
    result = run_ws(workspace, "--version", session=None, real_cli=True)
    assert result.ok
```

- `run_ws(root, *args, session="session-test", env=None, real_cli=False, cwd=None)` runs
  `Kernel(root, env=overlay).run(args)` **in the pytest process** by default. It supplies only the
  requested environment/session overlay and captures stdout/stderr into the returned `Result`;
  it does not mutate the process environment or cwd.
- `real_cli=True` starts a real `python -B tools/tools.py ...` process. It is reserved for the
  small process-contract suite; do not use it as the default for every assertion.
- `workspace` remains a `Path`, so path-oriented setup code needs no rewrite. It is the worker's
  normalized baseline: the `ReferenceWorkspace` helper restores all baseline bytes and removes
  files/directories added by the previous test before and after each test. `tmp_path` remains
  per-test for independent data. One `Kernel` is created per call; config, manifests, records
  and other workspace data are re-read each time. Imported code is cached by source content,
  never workspace data.
- `session=...` sets `WORKSPACE_SESSION_ID` in the invocation's environment overlay;
  `session=None` removes it; `env={...}` overrides after the session value. The process
  environment is untouched. CI's ambient `WORKSPACE_SESSION_ID` therefore cannot make
  `session=None` tests accidentally see a session.

The tool code must stay root-agnostic for this to work: mutable contracts and data come from
`ctx.root`, never from `Path(__file__)` or a module-level path. See `tools/README.md`.

## Instance data and the fixture

`copy_workspace` normalizes only instance-owned state before a test runs:

- host name `generic`, session environment `WORKSPACE_SESSION_ID`, repository command `workspace`;
- optional tools disabled and their `.agents/<tool>` areas removed;
- the owner-authored handbook area removed and any legacy `[tools.handbook]` enablement block
  removed; handbook remains available as a required, empty tool;
- state entries cleared; generated views folded only when state entries existed;
- session registry rows cleared.

The fixture copies the checkout without `.github/`; it keeps `tests/` because documentation,
ADRs and links refer to files in it. Each pytest worker owns its own normalized baseline and
resets it before/after every test; tests within a worker run serially, so state never crosses a
test. `copy_workspace` still creates independent roots for tests that need them. No hardlink
copy of mutable files is used. The normalized-copy rule comes from
[ADR 0036](../docs/decisions/0036-pytest-runs-on-a-normalized-reference-copy.md); execution is
root-bound and in-process per
[ADR 0045](../docs/decisions/0045-inject-the-workspace-root-and-run-tests-in-process.md).

Tests must not assume the live instance's configuration or records; a test that needs a
specialization enables or creates it explicitly in its temporary copy.

## Optional tools and the normalized baseline

Normalization disables optional tools only as a deterministic starting baseline for the reference
suite; it does not remove enabled coverage. Handbook is required and is cleared to its legal empty
state just like state records are cleared. The optional-tool tests enable their tool explicitly,
`tests/integration/workflows/test_optional_combinations.py` covers enabled combinations, and
[`tests/e2e/test_full_instance_relay.py`](e2e/test_full_instance_relay.py) enables the remaining
optional tools (identity and memory) and runs the final `check`.
[`tests/integration/instance/test_optional_gating.py`](integration/instance/test_optional_gating.py)
covers the disabled default, required handbook visibility and absent areas. A user's particular
enabled configuration is verified by `check`, not by running the reference suite against the live
instance. ADR 0043 records the required-handbook fixture change.

## Layout

Tests are organized by test level first.

```text
tests/unit/           pure functions and structural checks; no workspace copy and no process
tests/integration/    kernel/tool behavior against a temporary workspace; in-process by default
tests/e2e/            one fully specialized instance; one complete cross-session journey
```

Within `tests/integration/`, the subject is grouped by what the behavior is about:

```text
tools/<tool>/         one tool's behavior
kernel/               kernel's public behavior, startup/finish views, process contract and root isolation
instance/             one configured workspace: gating, ledger, spec
workflows/            behavior that spans tools, such as an optional-tool combination
```

A new tool gets `tests/integration/tools/<tool>/`. A new multi-tool workflow gets
`tests/integration/workflows/`. A configured-instance rule gets
`tests/integration/instance/`. `kernel/` stays separate because the kernel is not a tool.

`tests/integration/kernel/test_process_contract.py` is the real-process suite: actual entry,
`--version` without tools, cwd independence, session environment, exit codes/stdio and a
representative in-process/real parity matrix (success and failure, including resulting files);
`startup` and `finish` are part of the read-only success parity set.
`tests/integration/kernel/test_runtime_isolation.py` proves two roots do not share configuration
or data, world changes are visible on the next invocation and session/env overlays do not leak.

`tests/integration/kernel/test_startup.py` covers both lifecycle contracts and generated views:
the exact workspace startup and finish checklists, enabled `identity brief` and memory phase rows,
ascending numeric order from `startup_order`/`finish_order` rather than canonical tool order,
both views and their order fields absent from `spec` and root `--help`, invalid declarations
failing kernel discovery with exit 2 (zero, negative or boolean values, phase collisions,
required params, session requirement, forbidden finish or optional-startup mutations, dynamic
command declarations, tmp-kind command specs and protocol-manifest declarations), duplicate
static command paths rejected within one tool, disabled optional orders validated but excluded,
enabled optional orders inserted, the kernel `spec` row shown when no tool declares a startup
step, argument refusal, FINISH-2/ROUTE-5 regressions and the rerun-after-write wording.
`tests/integration/tools/handbook/test_handbook.py` covers the read-only `handbook routes`
view: active routes with page paths and triggers, empty-handbook no-op, argument refusal and
validation findings with no partial listing. `tests/integration/tools/check/test_docs_navigation.py`
covers `ROUTE-4` (a numbered AGENTS Start step containing the literal
`python tools/tools.py startup` and requiring its ascending order) and `ROUTE-3` (the generated
startup steps include `handbook routes`, reported at `tools/handbook/tool.toml`);
`test_onboarding.py` covers the startup view in AGENTS and the handbook owner pointer;
`test_architecture.py` covers `STARTUP-1`/`FINISH-1` seeing kernel-step collisions and rejecting
protocol-manifest and forbidden-mutation declarations, plus the `STARTUP-2`/`FINISH-2` owner
README failures. Aggregate `check` runs both phase families, including the kernel-step owner
document's `## Start`.

Generated-view format tests cover the table grammar and its exceptions:
`tests/integration/tools/state/test_views.py` (state table headers, order, pipe escaping and
empty sections), `identity/test_views.py` (role/offer/tenure tables, routing and empty sections),
`memory/test_index.py` and `memory/test_rank_search_recalls.py`,
`handbook/test_handbook.py` (index/routes tables, Page path, empty marker), `tmp/test_index.py`,
and `tests/unit/lib/test_view_table.py` for the shared cell/row helper. They assert the
record-index table shapes while keeping checklists and command views outside the table grammar;
see [generated view formats](../docs/reference/view-format.md).

Identity lifecycle tests in `tests/integration/tools/identity/` cover the pure charter and
one-append-only-TEN-log model: `test_lifecycle.py` covers assume/offer/accept, the stable TEN ID
returned by every event command, release and re-assume, brief routing, cross-record role moves
and view updates; `test_recover.py` covers explicit forced recovery and offer withdrawal;
`test_guards.py` covers the full office matrix, binding rules, line-order authority and offer
reuse; `test_history.py` covers `at` → TEN ID → line order (including ties deliberately reversed
from creation order), the local-date window, read flags and PER-ID ordering for roles and offers;
`test_checks.py` covers card purity (links, autolinks, raw HTML, indented/Setext headings),
strict ID/UTF-8 validation, TEN shape/event rules, pairing, legacy layout rejection, container
types, stale views, forged replay and the offer-to-handoff cross-checks; `test_robustness.py`
covers custom host session IDs, free-text event round-trips, concurrent `assume` serialization
and read-side retry during pair publication; `test_views.py` and `test_errors.py` cover route/view
output and malformed cards. `tests/unit/lib/test_markdown.py` locks duplicate-field rejection in
the shared parser.

Handoff lifecycle tests in `tests/integration/tools/state/test_handoff.py` cover receipt,
retirement and the explicit `supersede` replacement path: superseding pending and acknowledged
targets (including several at once), leaving unnamed current heads untouched, target validation
without partial writes (including broken event logs and incomplete target records), malformed
replay links and terminal shapes, malformed handoff ID timestamps, concurrent replacement, the
`handoff_review_days` check with acknowledgement not resetting the clock, its default and
invalid-setting validation, retirement and supersession resolving it, and the configurable window.
Protocol-contract tests in `tests/integration/tools/check/test_protocols.py` cover `emits` list
shape and both directions of `STM-5`: a matrix column must name a command, emitted event or
subscription, and every declared emitted event must have a matrix column.

`tests/integration/tools/update/test_update.py` also covers the update notice: notice output and
the success-only schema-2 cache, fresh-cache reads, local-version transitions, prerelease
labelling, sticky known updates beyond TTL, failure-no-write with retry on the next invocation,
the failure hint on stderr with exit 2, corrupt/source-mismatched/old-schema cache, disabled
and old-config defaults (including an ignored `notice_retry_minutes`), invalid config
validation and timeout plumbing. It also covers retry/deadline behavior: `max_retries` extra
attempts (0 disables them), any failed attempt including a timeout being retryable, the fixed
silent 1 s pause, one shared `total_timeout_seconds` budget across download `ls-remote` and
clones, deadline exhaustion with `network operation timed out after <N>s` and the notice
`network timeout` category, partial-clone cleanup, commit/VERSION validation not retried, and
`max_retries`/`total_timeout_seconds` config validation. Real `git` is exercised only against
local bare repositories created in `tmp_path`; no test contacts the network.

Exact-output assertions follow the [tool output contract](../docs/reference/output-contract.md):
results and check findings on stdout, diagnostics and `update: check failed` on stderr, exit
codes 0/1/2/3, one scope colon on event lines, no trailing period or Unicode arrow, check
summaries on stdout, and the `v`-prefixed version surfaces. Where possible, assert the contract
property (scope, stream, exit, prefix) rather than incidental prose.

`tests/e2e/` holds deterministic whole-instance journeys, not command matrices. Its first
scenario is described below; do not add an empty layer or a placeholder directory.

Do not create a directory named after a configuration property or test setup
detail. There is no `tests/optional`, `tests/features` or `tests/misc`:
`optional` is a manifest flag, not a boundary. Add a subject group only when it
names a stable subject and holds more than a single temporary arrangement.

A test case names the behavior and condition, not the implementation used to
arrange it.

## End-to-end tests

An e2e test proves that an assembled instance works as a whole: specialization, one complete
workflow across a session boundary, and the final invariants. It does not replace integration
coverage for individual commands, guards, errors or recovery paths, and it does not test model
or harness behavior; live agent behavior belongs to
[`docs/how-to/evaluate-a-skill.md`](../docs/how-to/evaluate-a-skill.md), recorded separately and
not as a CI gate. See [ADR 0033](../docs/decisions/0033-e2e-is-a-deterministic-instance-relay.md).

The first e2e, `tests/e2e/test_full_instance_relay.py`, specializes a temporary copy with all
remaining optional tools explicitly enabled, then relays one task across two sessions with
independent task and handoff records, a role offer/accept tenure chain, memory search/use and a handbook policy
page, ending in a green `check`. Handbook is required baseline and starts empty; enabling the
remaining optional tools is a fixture choice for coverage, not the template default or a
recommendation. It runs through the same public kernel in-process; the real entry/process
boundary is covered by the process contract suite.

E2E rules:

- one scenario is one continuous test; do not split a cross-session relay into independent
  fixtures or add ordering dependencies between tests;
- run against a temporary copy through the public kernel/CLI; authored records are written as a
  user or agent would write them, and no production command or test-only path is added for the
  test;
- no model, network, sleeps or live-workspace writes; use returned IDs, frontmatter facts,
  observable views and check exit codes, not exact timestamps or whole-file snapshots;
- mark long scenarios `slow`, but do not skip or xfail them; CI runs the e2e level;
- add a new scenario only for a new whole-instance journey (for example a second host), not for
  another command edge.

## Process contract

In-process execution is fast, but it cannot prove the real entrypoint or process boundary. The
small `@pytest.mark.process` suite covers that boundary: a fresh interpreter, real exit codes,
stdio, cwd independence, session binding and no-tools `--version`. A small in-process/real parity
matrix compares successes, failures and resulting files. The rest of the suite does not spawn a
CLI process; external commands that are part of a tool's behavior (git for `update` tests, a lock
holder in the session-ledger test) remain real processes.

Markers:

```text
slow       long e2e journey
process    real tools/tools.py subprocess contract
```

`python -B -m pytest -q -m "not slow"` is a quick maintenance run; CI runs the full suite.

## Coverage

Coverage is collected in the pytest processes (including xdist workers), not by wrapping every CLI
call in a coverage subprocess. The same suite provides behavior and coverage:

```text
python -B -m pytest -q -n 8 --cov=tools --cov=tmp/cache/pytest/tmp --cov-config=tests/coverage.ini --cov-report=term-missing
```

- `--cov=tools` measures the repository's kernel, host, lib and directly loaded helpers.
- `--cov=tmp/cache/pytest/tmp` measures tool code loaded from normalized temporary copies; the
  `[paths]` mapping in `tests/coverage.ini` folds `*/workspace/tools` back onto `tools`.
- `tests/coverage.ini` sets `data_file = tmp/cache/coverage/.coverage`; all coverage data stays
  under `tmp/cache/coverage/`, never at the repository root. The report floor is 75%.
- Real-CLI subprocesses from the process-contract tests are not measured by pytest-cov; the
  in-process integration suite covers the tool implementations.

The CI behavior step uses the same command with `-n auto` (smaller runners). A serial coverage
run may omit `-n 8` when debugging; results are equivalent.

## Rules

- Every workspace test runs against the fixture's normalized temporary workspace, which is reset
  before and after the test. No test writes to the real workspace.
- Integration and e2e tests use the in-process `Kernel` through `run_ws` by default; only a test
  that explicitly passes `real_cli=True` (or starts its own process to prove a process/lock
  contract) uses a subprocess. Tests do not import private tool internals except pure unit helpers.
- Unit tests may import pure helpers directly (`import lib`, `import host_core`); the test support
  module prepares the tool paths.
- No network and no ordering dependency. Do not sleep for ordering; a lock-contention test may
  hold the lock and use a bounded wait to prove blocking. Existing time-ordering tests may use a
  short bounded sleep to move a timestamp.
- Test-only dependencies live only in `tests/requirements.txt` (`pytest`, `coverage`,
  `pytest-xdist`, `pytest-cov`).
- Pytest cache and basetemp live under `tmp/cache/pytest/`. Parallel test runs should use
  `-n auto`; an isolated `--basetemp` is needed only when running multiple independent pytest
  sessions at once.
- Tool and test artifacts live under `tmp/cache/<tool>/`; the repository root stays authored-only.
  CI checks that the working tree is clean after pytest, coverage and check.
- A new test belongs to the level it exercises, then to the owner inside that level.
- When CLI output changes, update the exact-output test and the owner README/example in the same
  change. The contract's checklist in
  [the tool output contract](../docs/reference/output-contract.md) is the review list for the
  new line.
- Tests that edit imported Python code require a fresh process; no current test does this. Tests
  may edit workspace data/contracts between calls; the next invocation must observe those edits.
