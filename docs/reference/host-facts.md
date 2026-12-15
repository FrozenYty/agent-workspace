# Host facts

A specialization fills these facts before it is usable. They describe the environment the workspace
runs in, not the records it keeps. The host implementation and its port list live in
[`tools/host/README.md`](../../tools/host/README.md); this page is the instance-facing lookup.

## Instance facts

| Fact | Where | Meaning |
|---|---|---|
| Host label | `[host].name` in `config.toml` | The label shown for this instance. It is descriptive; it does not select a tool or a record. |
| Session environment | `[host].session_env` | The environment variable that carries the host session id. Unset means commands that require a session refuse. |
| Root identifier | `[repo].command` | The internal identifier generated views print (`workspace` by default); it is not a command to run. The entry is `python tools/tools.py`. |
| ID prefix length | `[ids].prefix_length` | Length of the prefixes issued by this instance. Changing it after records exist is a migration, not a setting. |
| Optional tools | `[tools.<name>].enabled` | Whether the kernel discovers an optional tool. A disabled tool contributes no commands and no area. |
| Tool history window | `[tools.<name>].history_days` | The bounded window for generated history views where the tool supports it. |

The specialization steps are in [`docs/how-to/specialize.md`](../how-to/specialize.md). Do not copy
the template facts into an instance without checking the session variable against the harness that
will run there.

## Host ports

| Port | Fact a caller may rely on |
|---|---|
| `fs` | Text reads, atomic writes, existence, listing, stat, mkdir and remove. An atomic write uses a sibling temporary file and replaces the target. |
| `clock` | Local ISO time with seconds by default and microseconds when requested; UTC datetime is timezone-aware; local date is the local calendar day. |
| `env` | A generic environment lookup. It is not a second session binding. |
| `session` | The session id from `[host].session_env`; absent when the variable is unset. |
| `lock` | An advisory cross-process exclusive lock. It is an extension: callers opt in; it is not a global write lock. |

The host imports the Python standard library only. It knows no record, identity, memory entry or
tool. Every other tool reaches the environment through the host, never by reading the session
environment itself.

## Platform facts

- The checkout requires Python 3.11 or newer; `tomllib` is used directly.
- The host is POSIX-or-Windows; the lock uses the platform primitive available on each.
- Paths are case-sensitive only where the filesystem is; a record ID is never assumed unique by
  case alone.
- The workspace is checkout-run: there is no package install, console script or virtualenv
  requirement.
- Runtime scratch is `tmp/`; it is disposable and never a deliverable.

## Optional capability facts

- `identity` also registers the state `succession` protocol. After enabling it, run `state fold`
  and `identity fold`, then both checks.
- `memory` creates its area and views from `memory index`; entries then live under
  `.agents/memory/entries/`; session recall checklists appear under `.agents/memory/recalls/` with
  the first `memory search`.
- With both disabled, `.agents/identity/` and `.agents/memory/` do not exist in the template.

## Verify the facts

```text
python tools/tools.py host check
python tools/tools.py spec
python tools/tools.py check
```

`host check` proves the ports the host claims. `spec` shows the commands and adapters the current
instance actually enabled. `check` proves the tree, not the host's local assumptions.
