# Specialize this checkout

A specialization is one configured checkout: its own `config.toml`, optional areas and session
binding. It is not a package install and it does not copy another workspace's records.

## Before you start

- Python 3.11 or newer.
- A fresh clone of this repository, or a deliberate copy of the template.
- If copying instead of cloning, exclude `.git`, the root `tmp/`, `__pycache__` and
  `.pytest_cache`; keep `tools/tmp/`.
- Read [`docs/reference/host-facts.md`](../reference/host-facts.md) first.
- Know which harness will provide the session environment variable.
- Do not install `tests/requirements.txt`: the behavior suite belongs to maintainers, not to a
  configured workspace.

## 1. Choose the workspace facts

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

Enable one only when the workspace has a real use for it. When enabling:

- identity: run `python tools/tools.py state fold`, then
  `python tools/tools.py identity fold`, then both checks;
- memory: run `python tools/tools.py memory index`, then
  `python tools/tools.py memory check`.

The exact effects are in [`docs/reference/architecture.md`](../reference/architecture.md) and the
tool's own README. A disabled optional tool must leave no area behind.

The `handbook` tool is also optional. When enabled, run
`python tools/tools.py handbook index` once, then author pages under
`.agents/handbook/entries/`; the tool README owns the page shape and commands.

## 3. Verify the host

```text
python tools/tools.py host check
```

Every base port should be `ok`. A session warning is acceptable only if the harness genuinely has
no session id for this run.

## 4. Verify the workspace

```text
python tools/tools.py check
```

`check` proves the layout, contracts and enabled tools. A green check is necessary, not sufficient;
the smoke step below still matters.

Do not run pytest here. The behavior suite is for a clean reference checkout and assumes a pristine
template; a configured workspace is verified by `check`, the optional-tool checks and the smoke
step.

## 5. Smoke the workspace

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

## Sync a generic change back to the template

A specialization will drift, and that is expected: it owns local facts, while the template owns the
general design. When a local discovery is true for every instance, it belongs in the template. Move
such a change by patch, and keep the two histories separate.

### What is generic

All four must hold:

- it names no machine path, personal record, local account or instance label;
- it answers a question any specialization can have, not only the current task of one checkout;
- a real local need produced it, and a local workaround was worse than the general rule;
- the template's own checks and behaviour suite can prove it.

If one line is false, the change stays local. A local improvement does not become a template
improvement because it was useful once.

### The flow

1. Discover the change locally and keep it in a commit you can revisit.
2. Re-derive the general form: remove instance names, paths and one-off thresholds.
3. Apply it in a clean template checkout and run its gates:
   `python tools/tools.py check`; when code or tests changed, also `python -B -m pytest`.
4. Commit and push it from the template's own checkout. The pushed commit is the public record; an
   unpublished commit is unfinished work.
5. Bring it back as a patch, never as a merge. From the specialization root:
   `git -C <template> format-patch -1 --stdout | git apply -`.
   When the trees differ, apply the same edit by hand.
6. Name the source in the specialization's commit message:
   `sync: <template>@<sha> — <change>`.
7. Run the specialization's `check` and commit it.

### Rules

- Never add a remote to a specialization; personal records stay on the machine that owns them.
- Never merge one history into the other. Each checkout records a different thing.
- Never move a specialization's private record into the template to make a check pass.
- Never change the template's format to fit one instance; change the instance's content instead.
- Generated views are regenerated, never synced: run the owning command in each checkout.
- A patch that no longer applies is re-derived by hand; a merge is not a shortcut.

### Done when

- the template commit is pushed and its checks are green;
- the specialization's history names the template commit it came from;
- the specialization's `check` exits 0;
- the change has one canonical home, and the other checkout points at it instead of copying it.

## Rollback

To return to the template:

1. disable the optional tools in `config.toml`;
2. keep or remove their authored areas deliberately, never as a side effect of the config change;
3. run `check` again;
4. do not import another workspace's generated views.

The template's value is that a fresh checkout is already coherent; a specialization is a set of
explicit choices, not a pile of local edits.
