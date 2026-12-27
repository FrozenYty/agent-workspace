# Tools, areas and roles

This page maps the workspace's tools to the areas they own and their owner documents. The system
layers and file tree live in [architecture.md](architecture.md); record fields, states and
commands live in each protocol reference or tool README. Every tool's stdout, stderr, exit
codes and line shapes follow the [tool output contract](output-contract.md); the owner README
owns its command-specific output and examples, and the contract owns the shared rules.

## Tools

The table is the current map, in canonical order: foundation tools first, other required tools by
name, then optional tools by name. Required and optional tools insert by name; only foundation
tools declare `base_order` (see [architecture.md](architecture.md)). A tool without an Area owns
no area. The map lists every tool, enabled or not; `spec` lists only enabled tools.

| Tool | Required? | Area | Role | Owner document |
|---|---|---|---|---|
| host | required (foundation) | — | Filesystem, clock, environment, session and advisory-lock ports. | [tools/host/README.md](../../tools/host/README.md) |
| check | required (foundation) | — | Aggregates tool checks and owns the repository contracts, including the session registry, start/finish declarations and the AGENTS boots; the green gate. | [tools/check/README.md](../../tools/check/README.md) |
| handbook | required | `.agents/handbook/` | Owner-authored local facts, policies and files, self-registered by key; routes are read at start through `handbook routes`; empty is valid. | [tools/handbook/README.md](../../tools/handbook/README.md) |
| state | required | `.agents/state/` | Records current work truth through task, handoff and succession protocols; generates current and history views; `state read` is startup step 10; reads the session registry for references. | [tools/state/README.md](../../tools/state/README.md) |
| tmp | required | `tmp/` | Managed scratch entries and tool-owned caches/probes; never a deliverable. | [tools/tmp/README.md](../../tools/tmp/README.md) |
| update | required | — | Reports template release status, prints a success-only cached notice as startup step 50 with silent retries bounded by one shared network deadline and downloads `from`/`to` snapshots under `tmp/cache/update/`; no protocol and no merge. | [tools/update/README.md](../../tools/update/README.md) |
| identity | optional | `.agents/identity/` | Durable persona cards and their session lease; a session is anonymous until it assumes one; enabled adds read-only startup `identity read` (15) and finish `identity check` (30). | [tools/identity/README.md](../../tools/identity/README.md) |
| memory | optional | `.agents/memory/` | Evidence-backed reusable claims with review, citations and session recall checklists; enabled adds read-only startup `memory list` (25) and finish `memory check` (20). | [tools/memory/README.md](../../tools/memory/README.md) |

The Role column is a map, not a manual: the owner README and the protocol reference own the exact
shape, commands and refusals. Optional tools are off by default and are enabled only by the
owner's explicit choice; see the [optional-tool policy](optional-tools.md). Handbook is required:
its area may be empty or absent, and its content is always owner-authored.

## Start and finish phases

Startup is the unconditional pre-work phase (context and baseline); Finish is the unconditional
pre-report closure phase and is strictly read-only over authored files and records. They are
distinct generated read-only root views. Orders are explicit per-phase command metadata, separate
from canonical tool order: a static `[[commands]]` entry may declare `startup_order` and/or
`finish_order`. Each phase has its own positive-integer namespace, unique across tool manifests,
disabled optional tools and kernel steps; a command may serve both (only `check` does). The
kernel validates before dispatch and owns the generated views. `spec` remains the capability
inventory with no `startup`/`finish` array or order fields.

- **Owner READMEs** own each step's procedure and failure response through `## Start` and
  `## Finish` (`STARTUP-2`, `FINISH-2`). Tool commands point to
  `tools/<name>/README.md#start` / `#finish`; the kernel-owned `spec` step (startup order 40)
  points to `tools/README.md#start`. There is no kernel finish step.
- **The kernel** owns the `startup` and `finish` views and the `spec` startup step;
  `KERNEL_FINISH_STEPS` is empty. `check` declares its own root command at startup order 30 and
  finish order 10 in `tools/check/tool.toml`.
- **`check`** owns `STARTUP-1`/`FINISH-1` (static declarations, per-phase uniqueness including
  kernel steps, no required params/session, optional-startup and all-finish read-only rules, no
  protocol-manifest orders), `STARTUP-2`/`FINISH-2` (owner README sections), `ROUTE-3` (workspace:
  generated startup steps include `handbook routes`) and `ROUTE-4`/`ROUTE-5` (the AGENTS Start
  and Finish steps require `python tools/tools.py startup` / `finish` and ascending order).
  Invalid declarations fail kernel discovery with exit 2 for ordinary dispatched commands
  (`--version` and `version` run before discovery).
- **`AGENTS.md`** keeps the fixed three-step Start. Its Finish begins with the finish view, reads
  each step's owner README `## Finish`, carries out the steps in ascending order and reports a
  failed finish step, then keeps the conditional pytest, skill `Done when`, status and report
  rules. Conditional procedures belong in Work or the owner READMEs, not Start.

Template-default workspace order: startup 10 `state read`, 20 `handbook routes`, 30 `check`, 40
`spec`, 50 `update notice`; finish 10 `check`. Enabling identity adds read-only startup 15
`identity read` and finish 30 `identity check`; enabling memory adds read-only startup 25
`memory list` and finish 20 `memory check`. With both enabled: startup 10/15/20/25/30/40/50 and
finish 10/20/30. The sibling knowledge template prints startup 30 `check`, 40 `spec`, 50
`update notice` and finish 10 `check`. See [architecture](architecture.md#start-and-finish-lifecycle-and-root-views),
[lifecycle](lifecycle.md), [ADR 0049](../decisions/0049-explicit-startup-order.md) and
[ADR 0050](../decisions/0050-two-phase-lifecycle.md).

## Ownership

- Each tool owns its area, commands and checks; it does not import another tool's internals.
- The command line is part of the interface: stdout is the answer, stderr is why there is no
  answer, and exits 0/1/2/3 mean result, negative verdict, unable to produce a result and
  refusal. Event lines follow the [output contract](output-contract.md); the kernel writes the
  root prefix once and a tool never includes it. Version surfaces print the `v`-prefixed
  release tag.
- Every write has one owner and one deterministic location: durable records and views in the
  owning area, regenerable tool output under `tmp/cache/<tool>/`; the repository root is
  authored-only. Tool output is not a place to store durable work.
- `host`, `check`, `handbook`, `state`, `tmp` and `update` always exist. A handbook area may be
  absent until its owner authors or indexes pages. An optional area exists only after its tool is
  enabled and its owning command creates it; a tool that was never enabled has no area. Disabling
  a tool removes its commands and protocol registration, but does not delete an already authored
  area or its records. Data deletion is a separate owner decision; follow the tool README's
  `Disable and roll back`.
- Records are authored or appended through their owning tool; generated views are read, never
  hand-edited. Use the host for files, time and session identity.
- Skills are methods, not tools. The tool map, skill packages and repository directories are
  separate inventories; adding a skill does not add a tool or an area.
- `check` is the aggregate gate and `host` exposes the base ports. A tool's owner README is the
  source for enablement effects, steps, verification and disabling; the
  [optional-tool policy](optional-tools.md) owns the owner-choice rules.
- The workspace session registry is a cross-area contract, not an area: `check` owns its contract
  and validation, the kernel writes it, and state/identity/memory read it. The file
  `.agents/sessions.md` is the read surface; there is no read command.
- Startup and finish are trigger/obligation phases, not record states: no phase STM, footer or
  config phase switch exists. Finish is strictly read-only, optional-tool startup is read-only,
  and only required `update notice` writes its disposable cache.

## Distinctions

- An area is a tool's property, not a generic bucket. Do not copy one tool's data into another
  area, or create a local substitute for a disabled tool.
- Current work truth belongs to the state records; other durable records and disposable scratch
  belong to their owners in the table. Each owner README defines its own record rules.
- Durable local facts, policies and owner files belong to handbook; scratch, downloads and
  experiments belong to `tmp/scratch`, and caches/logs to `tmp/cache/<tool>/`. A handbook page is
  not scratch, and a scratch entry is never promoted by copying it into handbook.
- A generated view is a convenience over authored records; when it disagrees with its owner
  command, run the command rather than editing the view.
