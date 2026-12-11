# tools — contract

`tools/` holds the workspace's programs. It is source only: no cache belongs here. The design
reasoning is in [`docs/explanation/tool-design.md`](../docs/explanation/tool-design.md); this page
is the local contract a tool change must obey.

## Shape

Each tool is a directory with a manifest, an entry module and an owner page:

```text
tools/<name>/
├── tool.toml      schema, name, summary, entry, commands, STM declaration
├── <name>.py      HANDLERS, extra_commands(), check(ctx)
└── README.md      the tool's contract
```

`tools/launcher/` is not a tool: it holds command templates and has no `tool.toml`. See its
[README.md](launcher/README.md).

The entry is whatever `tool.toml` names. A helper module is named `<tool>_<role>.py` — for
example `identity_views.py` or `memory_entry.py` — so that the tool's top-level imports cannot
collide with another tool's helper. A package directory is its own namespace; modules inside it,
such as `check/checks/docs.py`, need no tool prefix.

## Adapter architecture

A tool that grows capability is a **fixed engine plus discovered adapters**. The engine owns the
stable commands, validation and invariants; an adapter is a directory with a manifest and a
module. Adding an adapter changes no engine code and no kernel branch.

State protocols, memory kinds and sources, and tmp kinds are instances of this pattern. The tool
manifest and the adapter manifests are the extension points; the kernel only discovers and
validates them. A skill is not an adapter: it has no engine and is loaded by the harness.

## Manifest

`tool.toml` requires:

```toml
schema = 1
name = "<name>"           # matches the directory
summary = "<one line>"    # shown by the command surface
entry = "<name>.py"       # imported by the kernel
stm = "none" | "stm.md" | "protocols"

[[commands]]
path = ["..."]
summary = "..."
mutates = false
requires_session = false
```

`description`, `optional` and command params are optional. The kernel validates the manifest,
builds the command tree and refuses a command with no handler. `workspace spec` renders the same
surface a caller sees; do not maintain a second command list.

## Entry contract

A tool module exports:

- `HANDLERS: dict[tuple[str, ...], callable]` — static command handlers;
- `extra_commands()` — optional adapter-discovered commands, if the tool has adapters;
- `check(ctx) -> list[str]` — optional, read-only area checks.

A command receives `(ctx, argv)` and returns an exit code. A handler that mutates must say so in its
manifest. The tool's README owns its exact grammar and refusals; `--help` and `workspace spec` own
the printed surface.

## Boundaries

- A tool may use `tools/lib.py` and the host through `ctx`; it does not import another tool's
  internals.
- A tool never reads the session environment directly or replaces files directly. Use the host.
- Area rules live in the tool's `check(ctx)`. Repository-wide contracts belong under
  `tools/check/checks/`, not in a tool and not in `check.py`.
- A tool that needs a new record type or evidence source adds an adapter directory with a manifest;
  the engine and kernel stay fixed.
- `optional = true` means the kernel discovers the tool only when
  `[tools.<name>].enabled` is true. A disabled tool contributes no commands and no area.

## Caches

- Python bytecode is never written: every tool sets `sys.dont_write_bytecode` before importing
  its own modules, and the launchers set `PYTHONDONTWRITEBYTECODE=1`.
- A `__pycache__` or `.pyc` outside `tmp/` is a check failure, not an ignore rule.
- Other caches live under `tmp/cache/<tool>/`. Tools default to no cache; an opt-in cache
  belongs there, never beside the source.
- `tmp/` is the only regenerable root. There is no top-level `.cache`.

## Adding a tool

1. Create the directory, manifest, entry module and README.
2. Add one handler per static command and `check(ctx)` if the tool owns area rules.
3. Add an adapter directory only when the tool's engine is fixed and the domain supplies manifests.
4. Run `workspace spec`, `workspace check` and pytest.
5. Add a behavior test when the new branch can fail.

If the tool needs another tool's internals, the boundary is wrong: move the shared help into
`lib`, or keep the capability in its owner. A one-off task, a document or a second spelling of an
existing command does not earn a tool.
