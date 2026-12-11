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

A test directory names the smallest public boundary that can fail.

- `tests/<owner>/` — behavior of one production owner, such as `host`, `state`,
  `identity` or `memory`.
- `tests/integration/` — behavior that spans owners or requires the public
  `workspace` command, configuration, and multiple tools.

Do not create a directory named after a configuration property or test setup
detail. There is no `tests/optional`, `tests/features` or `tests/misc`:
`optional` is a manifest flag, not a boundary.

A test case names the behavior and condition, not the implementation used to
arrange it.

## Coverage

Coverage is collected from the CLI subprocesses, not from the pytest process.

```text
WS_COVERAGE=1 python -B -m pytest
python -m coverage combine
python -m coverage report --show-missing
```

The data file and the tool configuration live under `tests/coverage.ini` and
`tmp/cache/coverage/`; no coverage artifacts belong at the repository root. The
report has a 75% floor. The CI workflow runs the same three commands.

## Rules

- Every test runs against a temporary copy of the repository.
- Tests use the CLI through a subprocess; they do not import production modules,
  except for the pure parser checks under `tests/check/`.
- No test writes to the real workspace.
- No network, no sleeps, no ordering dependency.
- Test dependencies live only in `tests/requirements.txt`.
- Pytest cache and basetemp live under `tmp/cache/pytest/`.
- A new test belongs to the folder for the boundary it exercises.
