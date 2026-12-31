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
| Optional tools | `[tools.<name>].enabled` | Whether the kernel discovers an optional tool. A disabled optional tool contributes no commands; a never-enabled tool has no area, and disabling does not delete authored data. |
| Handbook | `.agents/handbook/` | Required and always available; content is owner-authored. An absent area or zero pages is valid; setup never authors a page. |
| Optional settings | `[tools.<name>].*` | Tool-owned settings such as history windows. Each tool README owns its settings and enablement steps. |

The guided and manual procedures are in [start.md](../how-to/start.md) and
[specialize.md](../how-to/specialize.md). Optional enablement is the owner's explicit choice; the
rules and the `## Enablement` contract live in
[optional-tools.md](optional-tools.md). Do not copy the template facts into an instance without
checking the session variable against the harness that will run there.

## Host ports

| Port | Fact a caller may rely on |
|---|---|
| `fs` | Lenient text reads, strict UTF-8 reads, atomic writes, existence, listing, stat, mkdir and remove. A regular-file read retries a transient Windows sharing violation for up to two seconds; a directory read fails immediately. An atomic write uses a sibling temporary file and replaces the target. |
| `clock` | Local ISO time with seconds by default and microseconds when requested; UTC datetime is timezone-aware; local date is the local calendar day. |
| `env` | A generic environment lookup. It is not a second session binding. |
| `session` | The session id from `[host].session_env`; absent when the variable is unset. |
| `lock` | An advisory cross-process exclusive lock. It is an extension: callers opt in; it is not a global write lock. |

The host imports the Python standard library only. It knows no record, persona, entry or tool.
Every other tool reaches the environment through the host, never by reading the session
environment itself.

## Platform facts

- The checkout requires Python 3.11 or newer; `tomllib` is used directly.
- The host is POSIX-or-Windows; the lock uses the platform primitive available on each.
- Paths are case-sensitive only where the filesystem is; a record ID is never assumed unique by
  case alone.
- The workspace is checkout-run: there is no package install, console script or virtualenv
  requirement.
- Workspace-owned runtime scratch is `tmp/`; it is disposable and never a deliverable. Harness-owned
  runtime temp is outside the workspace and outside this contract.

## Optional capability facts

- Optional tools are off by default, and whether to enable one is entirely the owner's choice.
  The tool's owner README `## Enablement` owns its effects, exact steps, verification and
  disabling; this page does not list current optional tools or their steps.
- Handbook is not optional and has no enablement switch. Its pages are owner records, not setup
  output; an empty handbook is valid and no page may be created merely to prove setup.
- Enabling a tool can register a state protocol, add commands, or create an empty area and
  generated views through its owning commands. It does not create user records.
- A tool that was never enabled has no commands, no area and no checks. Disabling a tool removes
  its commands and protocol registration but does not delete existing data; follow its
  `Disable and roll back` section. A tool that registers a protocol can make disabling unsafe
  while records for that protocol remain.
- With no optional tool enabled, no optional area exists in the template. Do not hand-create an
  optional area or copy its data into another area.

## Verify the facts

```text
python tools/tools.py host check
python tools/tools.py spec
python tools/tools.py check
```

`host check` proves the ports the host claims and prints the `session.id` row; read that row, not
only the exit code. `spec` shows the commands and adapters the current instance actually enabled;
the `## Tools` maps list every tool and are the source for discovering optional tools. `check`
proves the tree, not the host's local assumptions.
