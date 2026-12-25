# tests — reference behavior suite

This directory is the development-time behavior suite for the reference implementation. It is not a
tool, is not discovered by the kernel, and is not part of configuring a working workspace. A
configured workspace can run it against a normalized temporary copy; see
[ADR 0036](../docs/decisions/0036-pytest-runs-on-a-normalized-reference-copy.md).

## The two gates

```text
python tools/tools.py check   the current checkout; read-only; no pytest dependency
pytest            reference behavior in a normalized temporary copy
```

`check` verifies structure and contracts for the current checkout, including its instance-owned
configuration, records and optional areas. `pytest` verifies what the CLI does in a reference tree:
the fixture copies the checkout to a temporary directory, then resets instance-owned configuration
and data in that copy to template defaults. Tools, tests, docs and skills remain as checked out.
The fixture never writes to the real workspace. Pure unit tests skip the copy and subprocess.

A configured workspace can run both. A pytest failure points at reference tools, tests, docs,
skills or the fixture rather than at the instance's configuration or records; use `check` for the
current instance.

## Instance data and the fixture

`copy_workspace` normalizes only instance-owned state before a test runs:

- host name `generic`, session environment `WORKSPACE_SESSION_ID`, repository command `workspace`;
- optional tools disabled and their `.agents/<tool>` areas removed;
- the owner-authored handbook area removed and any legacy `[tools.handbook]` enablement block
  removed; handbook remains available as a required, empty tool;
- state entries cleared and the generated views folded;
- session registry rows cleared.

The rule comes from [ADR 0036](../docs/decisions/0036-pytest-runs-on-a-normalized-reference-copy.md).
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
tests/unit/           pure functions; no subprocess and no workspace copy
tests/integration/    public CLI behavior in a temporary workspace
tests/e2e/            one fully specialized instance; one complete cross-session journey
```

Within `tests/integration/`, the subject is grouped by what the behavior is about:

```text
tools/<tool>/         one tool's behavior
kernel/               the kernel's public CLI behavior
instance/             one configured workspace: gating, ledger, spec
workflows/            behavior that spans tools, such as an optional-tool combination
```

A new tool gets `tests/integration/tools/<tool>/`. A new multi-tool workflow gets
`tests/integration/workflows/`. A configured-instance rule gets
`tests/integration/instance/`. `kernel/` stays separate because the kernel is not a tool.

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
independent task and handoff records, persona succession, memory search/use and a handbook policy
page, ending in a green `check`. Handbook is required baseline and starts empty; enabling the
remaining optional tools is a fixture choice for coverage, not the template default or a
recommendation.

E2E rules:

- one scenario is one continuous test; do not split a cross-session relay into independent
  fixtures or add ordering dependencies between tests;
- run against a temporary copy through the public CLI; authored records are written as a user
  or agent would write them, and no production command or test-only path is added for the test;
- no model, network, sleeps or live-workspace writes; use returned IDs, frontmatter facts,
  observable views and check exit codes, not exact timestamps or whole-file snapshots;
- mark long scenarios `slow`, but do not skip or xfail them; CI runs the e2e level;
- add a new scenario only for a new whole-instance journey (for example a second host), not for
  another command edge.

## Coverage

Coverage is collected from the CLI subprocesses, not from the pytest process.
`tests/unit/` tests exercise production code directly; the integration suite
remains the source of subprocess coverage.

```text
WS_COVERAGE=1 python -B -m pytest
python -m coverage combine --rcfile=tests/coverage.ini
python -m coverage report --rcfile=tests/coverage.ini --show-missing
```

`tests/coverage.ini` sets `data_file = tmp/cache/coverage/.coverage`; the CI job
also exports `COVERAGE_FILE` and `COVERAGE_RCFILE` for every step. The data file
and its parallel fragments live under `tmp/cache/coverage/`; no coverage
artifacts belong at the repository root. The report has a 75% floor.
The CI workflow runs the same three commands. The pytest line uses POSIX shell
syntax; in PowerShell set `$env:WS_COVERAGE = "1"` first.

## Rules

- Every integration and e2e test runs against a temporary copy of the repository.
- Integration and e2e tests use the CLI through a subprocess; they do not import
  production modules. Unit tests may import pure helpers directly.
- No test writes to the real workspace.
- No network and no ordering dependency. Do not sleep for ordering; a lock-contention test may
  hold the lock and use a bounded wait to prove blocking.
- Test dependencies live only in `tests/requirements.txt`.
- Pytest cache and basetemp live under `tmp/cache/pytest/`.
- Tool and test artifacts live under `tmp/cache/<tool>/`; the repository root stays authored-only.
  CI checks that the working tree is clean after pytest, coverage and check.
- A new test belongs to the level it exercises, then to the owner inside that
  level.
