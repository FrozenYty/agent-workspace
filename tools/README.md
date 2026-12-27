# tools — contract

`tools/` holds the workspace's programs. It is source only: no cache belongs here. The design
reasoning is in [`docs/explanation/tool-design.md`](../docs/explanation/tool-design.md); this page
is the local contract a tool change must obey.

## Shape

Each tool is a directory with a manifest, an entry module and an owner page:

```text
tools/<name>/
├── tool.toml      schema, name, summary, entry, commands, protocol posture
├── <name>.py      HANDLERS, extra_commands(), check(ctx)
└── README.md      the tool's contract
```

The entry is whatever `tool.toml` names. A helper module is named `<tool>_<role>.py` — for
example `identity_views.py` or `memory_entry.py` — so that the tool's top-level imports cannot
collide with another tool's helper. A package directory is its own namespace; modules inside it,
such as `check/checks/docs.py`, need no tool prefix.

`tools/tools.py` is the thin process entry, `tools/kernel.py` is the root-bound kernel, and
`tools/lib.py` is the pure shared-helper module. They are infrastructure, not tools: they have no
manifest and no area.

## Runtime and context

The kernel is bound to one workspace root. The production entry resolves that root from the
checkout; a test passes the root of its temporary copy. No workspace root, host, config, session
or tool registry is a module global. The full rationale is
[ADR 0045](../docs/decisions/0045-inject-the-workspace-root-and-run-tests-in-process.md).

Handlers receive `ctx`; everything root- or host-bound comes from it:

- `ctx.root` / `ctx.path(...)` — the workspace data root;
- `ctx.config` — the freshly read config for this invocation;
- `ctx.host` — the root-bound host ports (`fs`, `clock`, `env`, `session`, `lock`);
- `ctx.session`, `ctx.tools`, `ctx.tool`;
- `ctx.now_stamp()`, `ctx.now_utc()`, `ctx.new_id(...)` — host-clock/ID helpers.

Rules for every tool and helper:

- do not create module-level workspace paths (`ROOT`, `AREA`, `TMP_ROOT`, `DIR`, ...), import-time
  workspace I/O or a cached host/config/session. `Path(__file__)` may locate only your own code
  and code-owned Python helper imports;
- read mutable contracts and data (manifests, protocols, STMs, kinds, sources, READMEs, docs,
  records) through `ctx.root` at call time, not through `Path(__file__)`. The same imported code
  serves different temporary roots in one process;
- use `ctx.host`/`ctx.config`/`ctx.now_*`/`ctx.new_id` rather than `os.environ`, `Path.cwd()`,
  `datetime.now()` or module-level state for workspace decisions. Do not change cwd or global env.
  (A tool's own external-command adapter, such as `update`'s git runner, may still build its
  subprocess environment; that is process plumbing, not workspace/session identity.)
- pass `ctx` (or explicit host/root values) into helpers; helpers do not reach back to globals;
- read current config/manifests/data on every invocation. Only imported Python code may be
  cached (by source content); never cache workspace state between calls.

The workspace checkout is the trusted code+data root for this template. This runtime seam is not
a sandbox and does not support an untrusted-workspace server; those cases need a separate code
root/effect policy.

## Adapter architecture

A tool that grows capability is a **fixed engine plus discovered adapters**. The engine owns the
stable commands, validation and invariants; an adapter is a directory with a manifest and a
module. Adding an adapter changes no engine code and no kernel branch.

State protocols, memory kinds and sources, and tmp kinds are instances of this pattern. The tool
manifest and the adapter manifests are the extension points; the kernel only discovers and
validates them. A protocol is a record-lifecycle contract: `protocol.toml` declares it and a
companion `stm.md` owns its state-transition matrix. Kinds, sources and field contracts are not
protocols and carry no STM. A skill is not an adapter: it has no engine and is loaded by the
harness.

## Manifest

`tool.toml` requires:

```toml
schema = 1
name = "<name>"           # matches the directory
summary = "<one line>"    # shown by the command surface
entry = "<name>.py"       # imported by the kernel
protocol = "none" | "protocol.toml" | "protocols"

[[commands]]
path = ["..."]
summary = "..."
mutates = false
requires_session = false
```

`description`, `optional`, `base_order` and command params are optional. `optional = true` marks
an optional tool; absent means required. `base_order` is a unique positive integer for foundation
tools only. The kernel validates the manifest, builds the command tree and refuses a command with
no handler.
`python tools/tools.py spec` renders the same surface a caller sees; do not maintain a second
command list.

## Root version

The root `VERSION` file is the only local version record (ADR 0041). `python tools/tools.py
--version`, `python tools/tools.py version` and `spec.version` read that root file through the
pure `lib.root_version(path)` helper and report the `v`-prefixed tag spelling: `workspace
v0.6.0`, and `spec.version` `"v0.6.0"`, for `VERSION` `v0.6.0`. `update status` reads the same
file and keeps the same `v` prefix. No code constant or second version file is maintained; a
missing or invalid `VERSION` is a usage error on these surfaces. The display rule is
[ADR 0047](../docs/decisions/0047-adopt-a-tool-output-contract.md), which amends
[ADR 0042](../docs/decisions/0042-version-surfaces-read-the-root-version.md); see the
[tool output contract](../docs/reference/output-contract.md).

## Tool order

Canonical order is derived from the manifests; there is no order field for ordinary tools:

1. foundation tools (`base_order` present), ascending by `base_order`;
2. other required tools (`optional` absent/false), ascending by name;
3. optional tools (`optional = true`), ascending by name.

`base_order` is a unique positive integer used only by foundation tools. New required or optional
tools insert by name with no kernel or check change; a new foundation tool declares `base_order`.
`optional` controls enablement only. `ARCH-1` checks the `## Tools` tables in architecture,
README and roles (membership, order and required/optional claims), `ARCH-2` checks every tool's
owner `README.md`, and `ARCH-3` checks the order of `[tools.<name>]` and `[ids.prefixes]` in
`config.toml`. `ARCH-4` checks the `## Enablement` contract of optional tools. The order policy is
recorded in
[ADR 0031](../docs/decisions/0031-tool-order-derives-from-base-order-and-names.md).

## Optional tools

`optional = true` marks a tool as owner-chosen. Optional tools ship disabled; whether to enable
one is entirely the owner's explicit choice, and no task, skill or assistant inference enables
it. The offer rules, response handling, and `## Enablement` contract are owned by
[the optional-tool policy](../docs/reference/optional-tools.md).

Every optional tool's owner README has one `## Enablement` section with these H3 subsections in
order: `Effects`, `Enable`, `Verify`, `Disable and roll back` (optional `When disabled` last).
`Effects` states what changes and what remains; `Enable` gives the exact config and steps;
`Verify` gives observable proof; `Disable and roll back` gives the off steps and data retention.
The section links the policy as a Markdown link and must not contain enablement criteria;
`ARCH-4` checks the structure, the paired `[tools.<name>]`/flag blocks, non-empty sections,
the Markdown policy link, and that non-optional tools do not declare `## Enablement`.

## Protocol posture

`protocol` declares where the tool's record protocol lives; `stm` never appears in `tool.toml`.
`stm` is only the companion matrix declared by a protocol manifest (`stm = "stm.md"`).

```text
protocol = "none"           no record protocol, no protocol.toml and no stm.md
protocol = "protocol.toml"  one protocol: root protocol.toml + stm.md
protocol = "protocols"      several protocols: protocols/<name>/protocol.toml + stm.md each
```

- Every protocol has exactly one STM; the manifest names `stm = "stm.md"` and the matrix header
  names the protocol. There is no STM without a protocol and no protocol without an STM.
- A protocol is a stateful record contract. A tool without a record lifecycle uses
  `protocol = "none"`; a kind, source or field contract does not become a protocol unless it owns
  states, guards and transitions.
- Single-protocol tools need no per-protocol module: their engine implements the protocol.
  Multi-protocol surfaces use `protocols/<name>/<name>.py` modules.
- Engine commands live in `tool.toml`; protocol commands live in `protocol.toml` and are exposed
  by the engine's `extra_commands()`. For a single-protocol tool the commands are unprefixed;
  a multi-protocol surface namespaces them under the protocol.
- The general standard is [`docs/reference/protocol.md`](../docs/reference/protocol.md); state and
  memory add their surface-specific rules in
  [`state-protocol.md`](../docs/reference/state-protocol.md) and
  [`memory-protocol.md`](../docs/reference/memory-protocol.md).

## Entry contract

A tool module exports:

- `HANDLERS: dict[tuple[str, ...], callable]` — static command handlers;
- `extra_commands(ctx)` — optional adapter-discovered commands, if the tool has adapters;
- `spec(ctx)` — optional tool-specific spec additions;
- `check(ctx) -> list[str]` — optional, read-only area checks.

A command receives `(ctx, argv)` and returns an exit code. A handler that mutates must say so in its
manifest. The tool's README owns its exact grammar and refusals; `--help` and `python tools/tools.py spec` own
the printed surface.

## Boundaries

- A tool may use `tools/lib.py` and the host through `ctx`; it does not import another tool's
  internals.
- A tool never reads the session environment directly or replaces files directly. Use the host.
- A tool has no ambient workspace state: root-bound paths, config and time come from `ctx`, and
  module import has no workspace side effect. The runtime rules above are part of the contract.
- Area rules live in the tool's `check(ctx)`. Repository-wide contracts belong under
  `tools/check/checks/`, not in a tool and not in `check.py`.
- A tool that needs a new record type or evidence source adds an adapter directory with a manifest;
  the engine and kernel stay fixed.
- A tool with a record lifecycle declares `protocol.toml` and its paired `stm.md`; a tool with
  `protocol = "none"` must not carry protocol files. See
  [`check/README.md`](check/README.md) for the `PROTO-*` and `STM-*` gates.
- `optional = true` means the kernel discovers the tool only when
  `[tools.<name>].enabled` is true. A disabled tool contributes no commands; a never-enabled
  tool has no area. Disabling after use does not delete authored data; follow its `Disable and
  roll back`. An area is created by the owning command, not by editing config.

## Output contract

Every CLI line a tool or check prints follows the [tool output contract](../docs/reference/output-contract.md)
(ADR 0047). It is an interface, not a style suggestion, and it has no legacy exception list:

- stdout is the answer; stderr is why there is no answer. Exit 0 means the command produced its
  result, 1 a negative verdict (findings and summary on stdout), 2 that it could not produce a
  result and 3 a policy or state refusal.
- A one-line event uses `<scope>: <event> [(<qualifier>)] [; <next step>]`: one scope colon
  (`update:`, or `<tool> <command>:` for a command-level verdict), lowercase event, a
  parenthesised qualifier, at most one next step with commands in backticks, no trailing period
  and ASCII `->`. The kernel writes the root command prefix once; a tool never includes it.
- Structured formats are not event lines: check findings keep `path: CODE message: detail`,
  check summaries end the report, label blocks use lowercase aligned keys, lists and views keep
  their own layout, JSON stays pure on stdout and a `new` command prints only its bare ID.
- Version surfaces use the release tag with its `v` prefix (`workspace v0.6.0`,
  `spec.version` `"v0.6.0"`).

`check` and `<tool> check` findings are stdout with exit 1; `update notice` reports a failed
check on stderr with exit 2 and stays silent (exit 0) when `notice = false`. Transient update
attempts are retried silently within `max_retries` and one shared `total_timeout_seconds`
deadline; the failure line appears only when attempts or the deadline are exhausted
([ADR 0048](../docs/decisions/0048-bound-update-retries-with-an-invocation-deadline.md)). New
output follows the checklist in the contract and updates its exact-output test and owner
README/example in the same change. The contract applies to both this template and the sibling
knowledge template.

## Outputs and caches

Every write has an owner and a deterministic location. The repository root is authored-only: no
tool writes a generated file, cache, probe or log there.

- Durable records and generated views belong to the owning tool's area; the owner README lists
  them.
- Regenerable output — cache, probe, log or temporary data — lives under `tmp/cache/<tool>/`.
  The key is the tool or owner name (`host`, `pytest`, `coverage`); `tmp` discovers any key,
  lists it and cleans it by key. No central registry or check entry is needed.
- A tool cleans transient output in `finally` and reports a cleanup failure with the path; an
  empty cache directory is acceptable, a leftover probe is a problem. `tmp cache clean <tool>` is
  the recovery.
- Tool output never goes to the repository root or `tmp/` root; `tmp/` root holds `index.md` and
  declared kind directories only.
- New tools declare their write locations in their owner README and add a test that their commands
  leave no residue outside them.

Python bytecode is never written: every tool sets `sys.dont_write_bytecode` before importing its
own modules, and the kernel does the same before importing `lib`. A `__pycache__` or `.pyc` outside
`tmp/` is a check failure, not an ignore rule. `tmp/` is the only regenerable root; there is no
top-level `.cache`. See
[ADR 0034](../docs/decisions/0034-tool-output-has-one-deterministic-location.md).

## Adding a tool

1. Create the directory, manifest, entry module and README.
2. Add one handler per static command and `check(ctx)` if the tool owns area rules. Follow the
   runtime rules: take root/config/host/time from `ctx`, pass `ctx`/host into helpers, read mutable
   contracts via `ctx.root`, and define no module-level workspace state.
3. If the tool writes anything, declare every write location in its owner README and add a test
   that commands leave no residue outside them: durable output in its area, regenerable output
   under `tmp/cache/<tool>/`. The directory key is the tool name; no registry entry is needed.
4. Declare `protocol = "none"` when the tool owns no record lifecycle; otherwise add
   `protocol.toml` + `stm.md` (or `protocols/` for several protocols) and declare its commands and
   contracts. A single protocol is implemented by the engine; a multi-protocol surface adds a
   module per protocol.
5. Add an adapter directory only when the tool's engine is fixed and the domain supplies manifests.
6. If the tool is optional, add `## Enablement` to its README using the contract above and link
   the optional-tool policy; `optional = true` is not enough.
7. Add the tool to the three `## Tools` maps (README, architecture, roles), and add config/prefix
   rows in canonical order if it has them. If it owns an area, add a row to the `AGENTS.md` area
   table (manual today).
8. Run `python tools/tools.py spec`, `python tools/tools.py check` and pytest.
9. Follow the [output contract](../docs/reference/output-contract.md) for every line the tool
   prints; add the exact-output test and the owner README example in the same change.
10. Add an in-process behavior test when the new branch can fail (see `tests/README.md`); a real
   subprocess test is only for entry/process behavior. Tests must prove workspace data changes are
   observed and that two roots do not leak when the tool has stateful caches.

If the tool needs another tool's internals, the boundary is wrong: move the shared help into
`lib`, or keep the capability in its owner. A one-off task, a document or a second spelling of an
existing command does not earn a tool.
