# Tool design

A tool is a program that answers a command. It is not an area, a record, a method or a catalog.
This page explains why the tool layer is shaped the way it is; the local contract is
`tools/README.md`, and the system map is `docs/reference/architecture.md`.

## The layer boundary

```text
host       standard-library ports: files, clock, environment, session, lock
kernel     discovery, manifest validation, command tree, dispatch
tools      programs that own commands and checks
areas      state, identity, memory, tmp
```

The host knows no record, identity or tool. The kernel knows no domain rule. A tool may use the host
and shared helpers, but never another tool's internals. An area owns data, not commands; a tool owns
commands, not a second copy of the data.

This direction is what keeps a new tool additive. A tool that needs a different domain adds an
adapter directory and a manifest entry; it does not edit the kernel or special-case the dispatcher.

## What earns a tool

A new tool must answer six questions before it is built:

1. Is the moment permanent, or an accident of today's data?
2. Does an existing artifact already answer it, or must a new interface say it?
3. Is it a second spelling of an interface the workspace already has?
4. Would it create a second truth — a second index, table, catalog or loader?
5. Can its check go red, and who is hurt when it does?
6. Does it belong at this layer?

A "no" is a reason not to build it. The same questions decide whether a command belongs in an
existing tool or in a new one.

## The shape of one tool

```text
tools/<name>/
├── tool.toml      manifest: identity, entry, commands, STM declaration
├── <name>.py      HANDLERS, extra_commands(), check(ctx)
└── README.md      the tool's contract
```

`tool.toml` creates the command surface. `HANDLERS` answers the static paths; `extra_commands()`
adds paths discovered from adapters; `check(ctx)` returns problems, not prose. The kernel validates
the manifest, resolves the command tree and dispatches. `workspace spec` prints the same surface a
caller sees.

A tool's README owns its contract and refusals. It does not repeat the shared shape, and it does not
copy command tables that `--help` or `workspace spec` already generate.

## Checks have owners

A tool owns the rules of its own area. Its `check(ctx)` is read-only and returns a list of problems
or an empty list. The check tool aggregates those results through `Context.check_all()`; one broken
tool check becomes a reported `CHECK-1`/`CHECK-2` problem instead of hiding every later check.

Repository-level contracts that no single tool owns live under `tools/check/checks/`: docs layout,
caches, STM declarations and skill packages. They run over the tree, not over a tool's internals.
The split is the rule: a tool owns its area; the check tool owns only the rules that span areas.

## Adapters, not a central registry

State protocols, memory kinds and memory sources are directories with manifests. The engine is
fixed; the adapters are discovered. Adding a record type or an evidence source does not add a branch
to the engine or a name to the kernel.

The same pattern applies at the tool layer: a new tool is discovered from its manifest, not listed
in `tools/tools.py`. There is no central catalog to keep in sync.

## Optional capabilities

A tool may declare `optional = true` and be enabled in `config.toml`. A disabled optional tool
contributes no commands and no area. The absence is real: another tool must not create its files,
copy its data into state, or pretend the capability exists.

Optionality is visible through `workspace spec` and the tool's own help. It is not encoded in a
record's name, a skill's name or a fallback directory.

## What does not belong here

- A Python package, `pyproject.toml` or console-script installation: this is a checkout-run
  workbench.
- A central tool index or generated catalog: the manifest and `workspace spec` are enough.
- A second skill loader or a stored prompt library: skills belong to the harness that loads them.
- Cache files beside source: caches belong under `tmp/cache/`.
- A tool for a one-off task, a document, or a second spelling of `grep`, `git` or the file reader.

## Adding a tool

1. Create `tools/<name>/` with a manifest, an entry module and a README.
2. Add `HANDLERS` for each static command and `check(ctx)` if the tool owns area rules.
3. Add adapter directories only if the engine is fixed and the domain supplies manifests.
4. Run `workspace spec`, `workspace check` and the behavior suite.
5. Add a behavior test when the new branch can fail.

If the tool would need another tool's internals, the boundary is wrong: move the shared help into
`lib`, or keep the capability in the owning tool.
