# 0050 — Start and Finish are a symmetric two-phase lifecycle

- **Status:** Accepted
- **Date:** 2026-12-28
- **Supersedes:** —
- **Superseded by:** —

> Amends the single-ordered-view and fixed-Start clauses of
> [ADR 0049](0049-explicit-startup-order.md): the startup view remains one phase, and the
> symmetric finish view and AGENTS Finish step join it. Also extends the root-view examples in the
> [tool output contract](../reference/output-contract.md) without changing its stream, event or
> version rules.

> Amended by [ADR 0053](0053-roles-hold-tenure-events.md): identity contributes startup 15
> `identity brief` and no finish row; aggregate `check` at finish 10 runs `identity check`. The
> symmetric two-phase lifecycle and admission rules are unchanged.

## Context

[ADR 0049](0049-explicit-startup-order.md) made the start of a session explicit: static manifest
commands declare `startup_order`, the kernel generates a read-only `startup` view, owner READMEs
own `## Start` procedures, and AGENTS keeps a fixed three-step Start. That solved the growing
boot runbook. It left the end of the session asymmetric: AGENTS hardcoded "Always run `check`",
optional memory and identity closure lived only in their owner READMEs/skills, and a new closing
obligation would again edit the centre. There was no closure view, no closure order and no owner
pointer for it. The start and end of a session were not governed by the same contract.

The desired shape is two unconditional bookends: **Startup** establishes pre-work context and a
baseline for every session; **Finish** closes the work against the tree before reporting for every
session. Finish must be safe to run unconditionally, so it is strictly read-only over authored
files and records. Neither phase is a task action or a reminder, and neither should require a
config choice to enforce.

Workspace closure needs are concrete. `check` is both the baseline gate and the final gate.
Enabled memory should present its index before derivation (`memory list`) and close with its
validation plus pending-recall review (`memory check`), without turning startup into a search,
citation or write. Enabled identity should present the current lease before acting (`identity
read`) and validate cards, leases and views before reporting (`identity check`), without assuming,
releasing or taking over a persona from a lifecycle phase. Both startup reads are read-only, and
both finish checks are read-only. Default template checkouts leave those optional tools disabled,
so their template phase views stay minimal.

Alternatives considered and rejected:

- **Startup only, plus a hardcoded footer, README checklist or finish hook in AGENTS.** A footer
  is just another central obligation that drifts from the owner procedure; a README list has no
  machine-checked order or owner pointer; a hook/script is a new execution mechanism whose
  read-only and unconditional properties are not evident from a manifest. The existing hardcoded
  `check` sentence was exactly this failure mode.
- **Model the phases as an STM or record state.** A start/finish phase is a trigger and obligation
  contract, not a persistent record lifecycle. A phase protocol would add states, events, records,
  a matrix and a writer for no user data; finish must not write at all. All existing record STMs
  already own their state and remain unchanged.
- **Per-tool or per-phase config toggles.** A config switch would duplicate admission and
  ownership, let a phase silently disappear, and require enablement policy for a required
  obligation. Enablement belongs to optional tools; a phase step itself is either admitted by
  the manifest/owner rules or not present.
- **Automatic or Harness-specific hooks.** A harness could call a preflight/finalizer
  automatically, but the checkout is harness-independent and has no hook contract; the views are
  portable instructions that agents run, and the tree does not depend on a particular harness.
- **Make Finish a tool or fold it into Startup.** A finish tool would grow the command surface for
  a view that does not execute handlers; putting finish rows in `startup` would make the pre-work
  phase also a pre-report phase and prevent a clean closure contract.

## Decision

1. **Two symmetric, distinct phases.** Start is the unconditional pre-work phase for context and
   a baseline; Finish is the unconditional pre-report closure phase for final checks. Every
   enabled session runs both. `startup` does not include finish steps, and `finish` does not
   include startup steps. Each phase has its own generated, read-only root view:
   `python tools/tools.py startup` and `python tools/tools.py finish`. Both take no arguments,
   run no tool command or handler (discovery still imports modules and calls
   `extra_commands(ctx)` where defined), print in ascending order with order, copyable command,
   summary and owner pointer (`tools/<name>/README.md#start` or `#finish`; kernel `spec` points
   to `tools/README.md#start`), and share the exact format:
   `<phase> — run these steps in ascending order`, blank line, `  <order>  python tools/tools.py
   <command>`, indented summary and `owner: ...`, blank line between steps. Root `--help` still
   lists tools only; `startup` and `finish` are views, not tools.
2. **Explicit numeric orders per phase.** A static `[[commands]]` entry in `tool.toml` may declare
   `startup_order = <positive integer>` and/or `finish_order = <positive integer>`. Presence is
   the obligation; there is no boolean phase flag. Each phase has its own unique namespace across
   all tool manifests, disabled optional tools and kernel-owned steps. Values are positive
   integers, not booleans; gaps are allowed and 10-spaced values are recommended. A command may
   carry both orders (only `check` does today). Declarations are static manifest commands only;
   dynamic `extra_commands` and protocol-manifest commands cannot carry either order.
3. **Declaration constraints.** A phase command takes no required params and has
   `requires_session = false`. Every finish command has `mutates = false`; finish is strictly
   read-only over authored files and records. Optional-tool startup commands also have
   `mutates = false`. A required-tool startup command may write only disposable cache; currently
   `update notice` is the sole such step, writing `tmp/cache/update/notice.toml`. Kernel discovery
   validates declarations before dispatch and exits 2 on an invalid or colliding value for
   ordinary dispatched commands (`--version` and `version` run before discovery).
4. **Kernel ownership stays narrow.** `KERNEL_STARTUP_STEPS` keeps the kernel-owned `spec` step at
   startup order 40. `KERNEL_FINISH_STEPS` is empty: there are no kernel-owned finish steps.
   `check` is a normal root command declared in `tools/check/tool.toml` at startup order 30 and
   finish order 10. No kernel-owned finish obligation is invented merely to populate the view.
5. **Current workspace orders.** Startup: 10 `state read`, 15 `identity read` (optional), 20
   `handbook routes`, 25 `memory list` (optional), 30 `check`, 40 `spec` (kernel), 50
   `update notice`. Finish: 10 `check`, 20 `memory check` (optional), 30 `identity check`
   (optional). Template defaults leave identity and memory disabled, so default startup is
   10/20/30/40/50 and default finish is 10 `check`; a locally enabled workspace with both
   optional tools on prints startup 10/15/20/25/30/40/50 and finish 10/20/30. Enabling only one
   optional tool adds only that tool's rows; disabling removes them. The current knowledge
   template uses the same kernel contract with startup 30 `check`, 40 `spec`, 50 `update notice`
   and finish 10 `check`; it has no optional tools, state or handbook.
6. **Admission tests.** Every phase step must pass all of: every enabled session runs it; it is
   useful every session; it is static with no required params and no session; it is safe
   (finish read-only; optional startup read-only; required startup only disposable cache); the
   declaring owner README has the matching `## Start` or `## Finish` section, and an optional
   tool's enablement `Effects`/`Verify` name the rows; it is not a task-triggered method.
   Explicitly excluded are task actions and mutations, admin/setup/repair, diagnostics, read
   conveniences, required params, session-required or protocol/dynamic commands, reminders and
   conditional methods. The [lifecycle reference](../reference/lifecycle.md) owns the full
   tool-by-tool scan. On the workspace that admits state read, handbook routes, update notice,
   check, and the optional memory list/check and identity read/check; it excludes everything else,
   including `memory search/use/write/verify/revise/retire/revive/index`,
   `identity assume/release/takeover/new/fold`, `host check`, `tmp`, `update status/download` and
   state/handbook administrative commands. On knowledge it admits only check and update notice;
   `library list` is a read convenience and `library search` is a task-triggered read-only method,
   not phase steps, and library/figures/tmp/host commands are otherwise task/admin/diagnostic.
   There is no phase STM or persistent phase state; all existing record STMs remain unchanged.
7. **Owner READMEs and the AGENTS boot.** `STARTUP-2` requires `## Start` for every startup owner
   and `FINISH-2` requires `## Finish` for every finish owner (tool or kernel-owned; no kernel
   finish owner exists today). Owner READMEs own exact procedures and failure responses.
   `ROUTE-4` keeps the numbered AGENTS Start step requirement; `ROUTE-5` requires a numbered
   Finish step containing `python tools/tools.py finish` and "ascending order". AGENTS Start
   keeps its fixed three steps and startup role. AGENTS Finish begins with that finish view,
   requires reading each step's owner README `## Finish`, carrying out the steps in ascending
   order, and reporting a failed finish step to the owner without silent skipping. The old
   hardcoded `Always run check` block is replaced by the finish view, whose order-10 step is
   `check`; the pytest conditions, skill `Done when`, `git status` check, three-part report and
   "a red check is not done" rule remain after/with it. `ROUTE-3` (workspace) still requires
   `handbook routes` in the startup steps.
8. **No footer, config, spec array or phase STM.** There is no end-of-output footer, no
   `[tools.*]` phase setting, no `spec.startup`/`spec.finish` array and no `startup_order` or
   `finish_order` field in `spec` or command help. `spec` remains the capability inventory and
   root `--help` still lists only tools. No phase protocol, STM, record field or execution log
   is added. The phases are an instruction/obligation contract, not stored state; existing
   record STMs are unchanged.
9. **Checks and machine locks.** `STARTUP-1` and `FINISH-1` validate the static declarations
   (positive integers, per-phase uniqueness including disabled optional tools and kernel steps,
   no required params, no session, and the mutation limits, including protocol-manifest
   rejection). `STARTUP-2`/`FINISH-2` validate owner README sections; `ROUTE-4`/`ROUTE-5`
   validate the AGENTS boot; `ROUTE-3` (workspace) validates the handbook route step. Exact-output
   tests lock generated views for default, disabled and enabled states.
10. **No migration.** There is no new config setting, record field, journal event, cache schema or
    data migration. A v0.7.0 workspace or v0.10.0 knowledge checkout merges the template-owned
    files, follows the two-phase boot, runs the gates and copies `VERSION` last; `VERSION` becomes
    `v0.8.0` / `v0.11.0`. Existing release tags remain immutable and the historical
    single-phase records remain history.

## Rationale

- **Symmetry makes closure governable.** Startup already had owner-declared orders, a generated
  view and an AGENTS rule. Giving Finish the same machinery lets `check` be the order-10 closure
  gate instead of a paragraph in AGENTS, and lets optional memory and identity supply read-only
  closing checks without naming them in generic AGENTS rules. New closure obligations edit a
  manifest, owner README and map instead of the centre.
- **Read-only Finish is safe unconditionally.** A session can run the finish view before
  reporting without risk of changing the result, records or views it is validating. Optional
  startup reads are likewise safe; the single cache-writing exception is required, explicit,
  disposable and already part of the update-notice contract. This is why the mutation rule is
  stricter for finish and optional startup than for required startup.
- **Explicit numbers and separate namespaces make the two checklists auditable and independent.**
  `check` can be 30 at start and 10 at finish; a gap lets an optional tool insert without
  renumbering; disabled optional declarations still reserve their orders, catching collisions
  before enablement. Per-phase uniqueness prevents a finish order from constraining startup.
- **No automatic mechanism keeps the template harness-independent.** Views are instructions, not
  hooks; the kernel renders truthful checklists with owner pointers, and checks prove declarations
  and docs, not that an agent executed them. This is the same honesty as the startup view.
- **Rejecting STM/config/footer preserves the boundary.** The phases have no persistent state to
  model; existing record STMs keep their owning tools. Config toggles would weaken an
  unconditional obligation and duplicate optional enablement. No footer or `spec` array adds a
  second truth or a silent surface.
- **The optional phase choices follow the admission rule.** `memory list` and `identity read`
  give unconditional, read-only context before work; `memory check` and `identity check` validate
  closure without writing. `memory search` mutates a recall checklist and requires a session;
  `memory use`/write and identity assume/release/takeover are conditional task actions; their
  absence from the phases preserves the distinction between enablement, startup context and task
  use. Knowledge has no such optional lifecycle: only its baseline/final gate and notice fit.

## Consequences

- New finish obligations require a unique `finish_order`, an owner README `## Finish`, updates to
  the lifecycle map/docs and tests. New optional-tool phase steps also update `Effects`, `Verify`
  and `Disable and roll back`. `STARTUP-1`, `STARTUP-2`, `FINISH-1`, `FINISH-2`, `ROUTE-3` and
  `ROUTE-4`/`ROUTE-5` keep declarations, owners and the AGENTS boot from drifting; exact-output
  tests lock the generated views.
- [ADR 0029](0029-memory-ranks-by-use-and-records-session-recalls.md) and
  [memory-protocol](../reference/memory-protocol.md) are amended where they said memory never adds
  itself to a workspace workflow: memory stays optional at enablement and skill-owned in method,
  but its enabled read-only phase rows now appear in the generic generated views. AGENTS carries
  the rows without naming memory in its Start/Finish boot.
- Default workspace startup remains 10 `state read`, 20 `handbook routes`, 30 `check`, 40 `spec`,
  50 `update notice`; default finish is 10 `check`. With both optional tools enabled, startup
  adds 15 `identity read` and 25 `memory list`, and finish adds 20 `memory check` and 30
  `identity check`. Knowledge startup remains 30/40/50 and finish is 10 `check`.
- `spec`, `--help`, manifest-independent consumers and event lines keep their shapes; `finish`
  is an additional read-only root view. A consumer wanting phase order reads the views or
  manifests; no structured `spec` export, config key, footer or STM exists.
- Adding, reordering or disabling a phase step is a manifest edit (or kernel table for a
  kernel-owned step) plus owner docs; canonical tool order, TOML key order and config do not
  change. Enabling an optional tool toggles its phase rows off/on with its commands.
- Finish steps are read-only, but an owner `## Finish` procedure may direct a later task-triggered
  write (for example resolving a pending recall after `check`). A finish step or later action that
  changes authored files or records invalidates the earlier pass; AGENTS requires rerunning
  `finish` before reporting so the final closure gate sees the final tree.
- The release updates AGENTS, owner READMEs, tools README, architecture, concepts, roles, output
  contract, optional-tool policy, lifecycle reference, README, roadmaps and apply guide, with
  exact-output and check tests; v0.8.0/v0.11.0 require no config, record, journal, figure,
  catalog, cache or schema migration from v0.7.0/v0.10.0.
- Like every instruction contract, `check` validates declarations and documentation, not whether
  an agent actually ran either view. No automatic harness hook or footer enforces execution.

## Revisit when

- A real finish obligation needs to mutate, require a session or accept required parameters;
  that would change the read-only/unconditional contract deliberately rather than weaken it.
- The phase lists become dense enough that numeric gaps or per-phase namespaces stop being
  self-explanatory, or a real dependency between phase steps needs a declared relation.
- A kernel-owned finish obligation appears (for example an invariant no tool can own); then add
  it to `KERNEL_FINISH_STEPS`, document its owner `## Finish`, and update the map and tests.
- A dynamic or adapter-discovered command, or a protocol-manifest command, genuinely needs a
  phase obligation; revisit the static-only rule and its validation together.
- A portable harness preflight/finalizer contract becomes available and reliable; reconsider
  automatic invocation only then. Until then, views remain agent-run instructions.
- A concrete workflow needs a phase toggle or a phase execution record; prefer fixing admission
  or scope before introducing config state or a new STM.
