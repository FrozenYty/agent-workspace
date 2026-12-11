# tests — behavior suite

This directory is the development-time behavior suite. It is not a tool and is
not discovered by the kernel.

## The two gates

```text
workspace check   current repository; read-only; no pytest dependency
pytest            temporary workspace copies; behavior and error paths
```

`check` verifies structure and contracts. `pytest` verifies what the CLI does.

## Layout

Tests are organized by test level first.

```text
tests/unit/           pure functions; no subprocess and no workspace copy
tests/integration/    public CLI behavior in a temporary workspace
tests/e2e/            real instance / launcher / complete workflow
```

Within `tests/integration/`, the owner subdirectory names the behavior under
test: `check/`, `host/`, `identity/`, `kernel/`, `memory/`, `state/`, `tmp/`.
Cross-owner behavior lives at the integration root, such as
`test_optional_gating.py`, `test_optional_combinations.py` and
`test_session_ledger.py`.

`tests/e2e/` is created only when the first real end-to-end test exists. Do not
add an empty layer or a placeholder directory.

Do not create a directory named after a configuration property or test setup
detail. There is no `tests/optional`, `tests/features` or `tests/misc`:
`optional` is a manifest flag, not a boundary.

A test case names the behavior and condition, not the implementation used to
arrange it.

## Coverage

Coverage is collected from the CLI subprocesses, not from the pytest process.
`tests/unit/` tests exercise production code directly; the integration suite
remains the source of subprocess coverage.

```text
WS_COVERAGE=1 python -B -m pytest
python -m coverage combine
python -m coverage report --show-missing
```

The data file and the tool configuration live under `tests/coverage.ini` and
`tmp/cache/coverage/`; no coverage artifacts belong at the repository root. The
report has a 75% floor. The CI workflow runs the same three commands.

## Rules

- Every integration test runs against a temporary copy of the repository.
- Integration tests use the CLI through a subprocess; they do not import
  production modules. Unit tests may import pure helpers directly.
- No test writes to the real workspace.
- No network, no sleeps, no ordering dependency.
- Test dependencies live only in `tests/requirements.txt`.
- Pytest cache and basetemp live under `tmp/cache/pytest/`.
- A new test belongs to the level it exercises, then to the owner inside that
  level.
