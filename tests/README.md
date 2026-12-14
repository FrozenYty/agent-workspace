# tests — reference behavior suite

This directory is the development-time behavior suite for the reference implementation. It is not a
tool, is not discovered by the kernel, and is not part of configuring a working workspace.

## The two gates

```text
python tools/tools.py check   the current checkout; read-only; no pytest dependency
pytest            the reference checkout; temporary workspace copies
```

`check` verifies structure and contracts for any checkout. `pytest` verifies what the CLI does in a
pristine reference tree. They do not replace each other.

A configured workspace needs `python tools/tools.py check` and its optional-tool checks. Run `pytest` only when
changing the reference implementation's code or tests.

## Layout

Tests are organized by test level first.

```text
tests/unit/           pure functions; no subprocess and no workspace copy
tests/integration/    public CLI behavior in a temporary workspace
tests/e2e/            real instance / complete workflow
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

`tests/e2e/` is created only when the first real end-to-end test exists. Do not
add an empty layer or a placeholder directory.

Do not create a directory named after a configuration property or test setup
detail. There is no `tests/optional`, `tests/features` or `tests/misc`:
`optional` is a manifest flag, not a boundary. Add a subject group only when it
names a stable subject and holds more than a single temporary arrangement.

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
