# Tool design

A tool is a program that answers a command. It is not an area, a record, a method or a catalog.
This page explains why the tool layer is shaped the way it is; the local contract is
`tools/README.md`, and the system map is `docs/reference/architecture.md`.

## The layer boundary

```text
host       standard-library ports: files, clock, environment, session, lock
lib        pure shared helpers; embedded host-taking helpers for the session registry
kernel     root-bound Kernel/Context, discovery, manifest validation, command tree, dispatch
tools      programs that own commands and checks
areas      handbook, state, tmp, and optional tool-owned areas
```

The host knows no record, identity or tool. `lib` owns no root, host or mutable process state. The
kernel knows no domain rule; it is bound to one workspace root and supplies a `Context` to tools.
A tool uses that context and pure shared helpers, but never another tool's internals. An area owns
data, not commands; a tool owns commands, not a second copy of the data.

This direction is what keeps a new tool additive. A tool that needs a different domain adds an
adapter directory and a manifest entry; it does not edit the kernel or special-case the dispatcher.

## Context is the root seam

The checkout is the workspace, but a tool does not discover that by looking at its own file path.
The process entry resolves the checkout root and creates a `Kernel`; tests create the same
`Kernel` over a normalized temporary copy; another adapter may resolve a root its own way. Each
invocation gets a `Context` carrying the root, config, host, session and tool registry. Handlers
and checks take `ctx`; helpers take `ctx` or explicit host/root values. No module-level workspace
path, host singleton, config or tool registry exists.

The code/data rule follows from that seam: `Path(__file__)` locates only code and code-owned Python
helpers; manifests, protocols, STMs, kinds, sources, docs, READMEs and records are read through
`ctx.root` at call time. One imported tool module can therefore serve different temporary roots
in one process. Workspace data is re-read on every invocation; only compiled code may be cached.

This is deliberately a narrow dependency-injection seam, not a plugin or capability framework. It
is enough for the trusted checkout-run template. A separate trusted code root, output streams,
effect services or snapshot/transaction semantics are future additions at the same seam when a
real adapter needs them. See
[ADR 0045](../decisions/0045-inject-the-workspace-root-and-run-tests-in-process.md) and the
contract in [`tools/README.md`](../../tools/README.md).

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
├── tool.toml
├── <name>.py
└── README.md
```

The manifest declares the tool's identity, entry and command surface. The entry module answers
those commands; the README owns the tool's contract and refusals. The exact manifest fields and
entry exports are in [`tools/README.md`](../../tools/README.md); this page does not repeat them.

`python tools/tools.py spec` renders the capability surface a caller sees and
`python tools/tools.py startup` / `finish` render the ordered phase checklists from command
metadata, so a tool does not maintain a second command list in prose. The two phases and their
admission rules are in the [start and finish lifecycle](../reference/lifecycle.md).

## Checks have owners

A tool owns the rules of its own area. Its check is read-only and returns problems, not prose;
any write is ephemeral under `tmp/cache/<tool>/` — a probe that the tool removes before
returning, or a documented write lock such as state's or identity's. The check tool aggregates those results
through `Context.check_all()`; one broken tool check becomes a reported `CHECK-1`/`CHECK-2`
problem instead of hiding every later check.

Repository-level contracts that no single tool owns live under `tools/check/checks/`: docs layout,
caches, relative links, STM declarations and skill packages. They run over the tree, not over a
tool's internals. The split is the rule: a tool owns its area; the check tool owns only the rules
that span areas.

The workspace session registry is a current example. It spans the kernel writer, state records,
identity tenure events and memory citations, so no single tool owns it: `check` owns its contract
and `LEDGER` check, the kernel writes it, and the tools read it for their own references. The
file is the read surface; the lock is the writer's runtime under `tmp/cache/kernel/`.

## The tool family is an adapter architecture

A tool that grows capability is a **fixed engine plus discovered adapters**. The engine owns the
stable commands, validation and invariants. An adapter is a directory with a manifest and a module;
the engine discovers it and validates it. Adding an adapter edits no engine code and no kernel
branch.

State protocols, memory kinds and sources, and tmp kinds are instances of this pattern. Protocols
and their companion STMs are one unit: a protocol owns a record lifecycle, kinds and sources own
content and evidence contracts. The same principle applies to the tool layer itself: a new tool is
discovered from its manifest, not listed in `tools/kernel.py`. There is no central catalog to keep
in sync.

This is a ports-and-adapters shape, not a plugin system: the adapter is a declared extension of an
engine that already exists, not arbitrary code injected into the kernel. The first instance of the
pattern is recorded in [ADR 0003](../decisions/0003-adapter-architecture.md); the local contract is
in [`tools/README.md`](../../tools/README.md).

## Optional capabilities

A tool may declare `optional = true` and be enabled in `config.toml` by the owner's explicit
choice. A disabled optional tool contributes no commands and no checks; a never-enabled tool has
no area, and disabling does not delete an existing area. The absence of a never-enabled capability
is real: another tool must not create its files, copy its data into state, or pretend the
capability exists.

The `## Tools` maps list every tool, enabled or not; `spec` and `--help` list only enabled
tools; `startup` lists only enabled tool startup steps plus the kernel `spec` row, and `finish`
lists only enabled tool finish steps (there are no kernel finish steps). Optional tools may add
read-only phase rows when enabled; the lifecycle reference owns admission.
Optionality is not encoded in a record's name, a skill's name or a fallback
directory.
Each optional tool's owner README owns its effects, steps and disabling; the policy and
`## Enablement` contract are in
[`optional-tools.md`](../reference/optional-tools.md).

Handbook is deliberately not in that set. It is the only durable home for owner-authored local
facts, policies and reference files, so the capability is always available; its empty state is
valid and setup never creates a page. The `handbook routes` startup step, printed by the
kernel's generated `startup` view, is what turns its routes into an operative contract. See
[ADR 0043](../decisions/0043-handbook-is-required-and-its-routes-are-read-before-work.md).

## What does not belong here

- A Python package, `pyproject.toml` or console-script installation: this is a checkout-run
  workbench.
- A central tool index or generated catalog: the manifest and `python tools/tools.py spec` are enough.
- A second skill loader or a stored prompt library: skills belong to the harness that loads them.
- Cache or probe files beside source: tool-owned output belongs under `tmp/cache/<tool>/`.
- A tool for a one-off task, a document, or a second spelling of `grep`, `git` or the file reader.

The procedure for adding one lives in [`tools/README.md`](../../tools/README.md). If the tool would
need another tool's internals, the boundary is wrong: move the shared help into `lib`, or keep the
capability in the owning tool.
