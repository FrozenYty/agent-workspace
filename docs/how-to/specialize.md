# Specialize this checkout

A specialization is one instance of the workbench: a checkout with its own `config.toml`, optional
areas and session binding. It is not a package install and it does not copy another instance's
records.

## Before you start

- Python 3.11 or newer.
- A fresh clone of this repository, or a deliberate copy of the template.
- Read [`docs/reference/host-facts.md`](../reference/host-facts.md) first.
- Know which harness will provide the session environment variable.

## 1. Choose the instance facts

Edit `config.toml` in this order:

```toml
[host]
name = "<instance label>"
session_env = "<the harness variable>"

[repo]
command = "<the command this checkout installs>"
```

- `host.name` is a label, not a dispatcher.
- `session_env` must be the exact variable the harness sets. If it is wrong, every
  `requires_session` command refuses.
- `repo.command` is the command a launcher may install. The checkout always remains runnable as
  `python tools/tools.py`.

Do not add a `[features]` table. Each tool owns its own settings under `[tools.<name>]`.

## 2. Decide the optional tools

The template ships with both optional tools disabled:

```toml
[tools.memory]
enabled = false

[tools.identity]
enabled = false
```

Enable one only when the instance has a real use for it. When enabling:

- identity: run `python tools/tools.py state fold`, then
  `python tools/tools.py identity fold`, then both checks;
- memory: run `python tools/tools.py memory index`, then
  `python tools/tools.py memory check`.

The exact effects are in [`docs/reference/architecture.md`](../reference/architecture.md) and the
tool's own README. A disabled optional tool must leave no area behind.

## 3. Verify the host

```text
python tools/tools.py host check
```

Every base port should be `ok`. A session warning is acceptable only if the harness genuinely has
no session id for this run.

## 4. Verify the workspace

```text
python tools/tools.py check
python -B -m pytest
```

`check` proves the layout, contracts and enabled tools. `pytest` copies the tree and proves
behavior. A green check is necessary, not sufficient; the smoke step below still matters.

## 5. Smoke the instance

```text
python tools/tools.py spec
python tools/tools.py state read
```

`spec` should list only the tools and commands enabled in this instance. `state read` should print
the current view; an empty state is valid at the start.

Make one real state record and one hand-off through the enabled state protocol, then run `check`
again. This proves the session binding, not just the file layout.

## Done when

- `host check` has no base failure;
- `check` exits 0;
- pytest passes;
- `spec` reflects exactly the chosen optional tools;
- the session id resolves for a `requires_session` command;
- no optional area exists for a disabled tool;
- the instance facts are committed in `config.toml`, not only in a conversation.

## Rollback

To return to the template:

1. disable the optional tools in `config.toml`;
2. keep or remove their authored areas deliberately, never as a side effect of the config change;
3. run `check` and pytest again;
4. do not import another instance's generated views.

The template's value is that a fresh checkout is already coherent; a specialization is a set of
explicit choices, not a pile of local edits.
