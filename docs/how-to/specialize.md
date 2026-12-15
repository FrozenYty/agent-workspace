# Specialize this checkout

A specialization is one configured checkout: its own `config.toml`, optional areas and session
binding. It is not a package install and it does not copy another workspace's records.

To take a change that is true for every instance back to the template, see
[sync a generic change back to the template](sync-with-template.md).

## Before you start

- Python 3.11 or newer.
- A fresh clone of this repository, or a deliberate copy of the template.
- If copying instead of cloning, exclude `.git`, the root `tmp/`, `__pycache__` and
  `.pytest_cache`; keep `tools/tmp/`.
- Read [`docs/reference/host-facts.md`](../reference/host-facts.md) first.
- Know which harness will provide the session environment variable.
- Do not install `tests/requirements.txt`: the behavior suite belongs to maintainers, not to a
  configured workspace.

## Choose the workspace facts

Edit `config.toml` in this order:

```toml
[host]
name = "<workspace label>"
session_env = "<the harness variable>"

[repo]
command = "<the command this checkout installs>"
```

- `host.name` is a label, not a dispatcher.
- `session_env` must be the exact variable the harness sets. If it is wrong, every
  `requires_session` command refuses.
- `repo.command` is the internal identifier generated views print (`workspace` by default); it is
  not a command to run. The entry is `python tools/tools.py`; a short name is the user's own shell
  alias or function, outside the repository.

Do not add a `[features]` table. Each tool owns its own settings under `[tools.<name>]`.

## Decide the optional tools

The template ships with the three optional tools disabled, in canonical optional order
(`handbook`, `identity`, `memory`):

```toml
[tools.handbook]
enabled = false

[tools.identity]
enabled = false

[tools.memory]
enabled = false
```

Enable one only when the workspace has a real use for it, and offer or decide them in canonical
order: `handbook`, `identity`, `memory`. When enabling:

- handbook: run `python tools/tools.py handbook index` once, then author pages under
  `.agents/handbook/entries/`; the tool README owns the page shape and commands;
- identity: run `python tools/tools.py state fold`, then
  `python tools/tools.py identity fold`, then both checks;
- memory: run `python tools/tools.py memory index`, then
  `python tools/tools.py memory check`.

The exact effects are in [`docs/reference/architecture.md`](../reference/architecture.md) and the
tool's own README. A disabled optional tool must leave no area behind.

## Verify the host

```text
python tools/tools.py host check
```

Every base port should be `ok`. A session warning is acceptable only if the harness genuinely has
no session id for this run.

## Verify the workspace

```text
python tools/tools.py check
```

`check` proves the layout, contracts and enabled tools. A green check is necessary, not sufficient;
the smoke step below still matters.

Do not run pytest here. The behavior suite is for a clean reference checkout and assumes a pristine
template; a configured workspace is verified by `check`, the optional-tool checks and the smoke
step.

## Smoke the workspace

```text
python tools/tools.py spec
python tools/tools.py state read
```

`spec` should list only the tools and commands enabled in this workspace. `state read` should print
the current view; an empty state is valid at the start.

Make one real state record and one hand-off through the enabled state protocol, then run `check`
again. This proves the session binding, not just the file layout.

## Done when

- `host check` has no base failure;
- `check` exits 0;
- `spec` reflects exactly the chosen optional tools;
- the session id resolves for a `requires_session` command;
- no optional area exists for a disabled tool;
- the workspace facts are committed in `config.toml`, not only in a conversation.

## Roll back to the template

To return to the template:

1. disable the optional tools in `config.toml`;
2. keep or remove their authored areas deliberately, never as a side effect of the config change;
3. run `check` again;
4. do not import another workspace's generated views.

The template's value is that a fresh checkout is already coherent; a specialization is a set of
explicit choices, not a pile of local edits.
