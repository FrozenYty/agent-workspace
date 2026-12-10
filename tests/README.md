# tests — behavior suite

This directory is the development-time behavior suite. It is not a tool and is
not discovered by the kernel.

## The two gates

```text
workspace check   current repository; read-only; no pytest dependency
pytest            temporary workspace copies; behavior and error paths
```

`check` verifies structure and contracts. `pytest` verifies what the CLI does.

## Rules

- Every test runs against a temporary copy of the repository.
- Tests use the CLI through a subprocess; they do not import production modules.
- No test writes to the real workspace.
- No network, no sleeps, no ordering dependency.
- Test dependencies live only in `tests/requirements.txt`.
- Pytest cache and basetemp live under `tmp/cache/pytest/`.
- A new test belongs to the folder for the boundary it exercises.
