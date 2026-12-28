# Start and finish lifecycle

This is the normative reference for the two lifecycle phases of both templates: **Startup** (the
generated `startup` view) and **Finish** (the generated `finish` view). It owns the phase semantics,
admission tests and the human map of current orders. The generated views are authoritative; owner
READMEs own each step's procedure and failure response, and the checks own the machine-checkable
declarations. The decision is [ADR 0050](../decisions/0050-two-phase-lifecycle.md), which amends
[ADR 0049](../decisions/0049-explicit-startup-order.md).

## Phase semantics

- **Startup is the unconditional pre-work phase.** Every enabled session runs it before acting,
  to establish context and a baseline: current work truth, local policy, baseline validation,
  the enabled command surface and the advisory update notice. It is not a task-triggered method.
- **Finish is the unconditional pre-report closure phase.** Every enabled session runs it before
  reporting, to close the work against the tree: the aggregate gate and any enabled optional
  closure checks. Every finish command is strictly read-only over authored files and records:
  it declares `mutates = false` and writes no record, view, cache or other durable output.
  (The aggregate `check` keeps its documented ephemeral lock and removed host probe under
  `tmp/cache/`; those are existing runtime mechanics of a read-only check, not authored writes.)
- **The phases are symmetric but distinct.** `startup` never includes the finish steps, and
  `finish` never includes the startup steps. A command may serve both phases only by declaring
  both orders separately, as `check` does. Both are obligations for every enabled session, not
  only for sessions that changed code, tests, records or docs.
- **Both views are generated, read-only root views.** Each takes no arguments, runs no tool
  command or handler (discovery still imports tool modules and calls their `extra_commands(ctx)`
  where defined), and prints its steps in ascending numeric order with the order, copyable
  command, step summary and owner pointer (`tools/<name>/README.md#start` or `#finish`; the
  kernel-owned `spec` step points to `tools/README.md#start`). Root `--help` still lists tools
  only; `startup` and `finish` are views, not tools.
- **The exact view format is fixed.** The header is
  `startup — run these steps in ascending order` or
  `finish — run these steps in ascending order`, followed by a blank line and, for each step,
  `  <order>  python tools/tools.py <command>`, the indented summary and the indented
  `owner: ...` line, with a blank line between steps. The exact default outputs live in the
  [tool output contract](output-contract.md).
- **There is no automatic harness hook, footer or phase state.** The views are explicit
  checklists the agent is required to run; no harness invokes them automatically, no output
  footer reminds the agent to run them, and no execution record or state machine is stored.
  Compliance is an instruction contract, like other AGENTS obligations.

## Admission tests

Every phase step must pass **all** of these tests. Passing some is not enough; when in doubt,
leave a command out of both phases.

| Test | Requirement |
|---|---|
| Every enabled session | The step is unconditional and runs in every session using the checkout, not only when a task, area, file type or owner request triggers it. |
| Useful every session | The step provides real context or closure on every run. A reminder or a rarely useful extra is not enough. |
| Static and runnable as shown | The step is a static `[[commands]]` command in `tool.toml`; it has no required params (optional params with defaults are allowed), declares `requires_session = false`, and does not rely on a dynamic/adapter or protocol-manifest declaration. |
| Safe | Finish commands are strictly read-only (`mutates = false`). Optional-tool startup commands are read-only (`mutates = false`). A required-tool startup command may write only disposable cache; currently `update notice` is the only such step (it writes `tmp/cache/update/notice.toml`). |
| Owned | The declaring tool's owner README has the matching `## Start` or `## Finish` section with the procedure and failure response (`STARTUP-2` / `FINISH-2`). For an optional tool, the enablement `Effects` and `Verify` name the added phase rows. |
| Not a task-triggered method | It is an unconditional lifecycle obligation, not a skill, task action, conditional workflow or convenient shortcut. A skill may tell the agent when to use a command; that does not make it a phase step. |

Explicitly excluded:

- **Task actions and mutations** - claiming work, verifying an entry, building figures, searching
  memory, using a citation, assuming or releasing a lease, creating records, indexing, folding or
  downloading. These depend on the task and often write; they remain task-triggered or
  administrative commands, never phase steps.
- **Administration, setup and repair** - enabling tools, creating areas/views, rebuilding indexes,
  migrating, downloading or taking over. They are conditional or mutating.
- **Diagnostics** - live environment or network queries such as `host check` and `update status`.
  They are explicit probes for a need, not unconditional obligations; `host check` also writes an
  ephemeral probe and is run when host facts matter.
- **Read conveniences** - ordinary lists, search and views that are useful only when a reader
  asks for them. Being read-only does not make a command a phase step.
- **Required arguments, session requirements, protocol/dynamic declarations** - a phase step must
  run as printed with no required input or session, and only a static manifest command can carry
  an order. Dynamic `extra_commands` and protocol-manifest commands cannot.
- **Reminders and speculative checks** - a step is not added merely to remind the agent of an
  existing rule, and a "might be useful" check is not admitted without passing all six tests.

## Order metadata and checks

- `startup_order` and `finish_order` are optional positive integers on a static `[[commands]]`
  entry in `tool.toml`; presence makes the command a phase obligation. There is no `startup` or
  `finish` flag. A command may carry both orders. Each phase has its own namespace: values are
  unique within the phase across all tool manifests, disabled optional tools and kernel-owned
  steps. Gaps are allowed; 10-spaced values are recommended where possible.
- A boolean, zero or negative value, a required param, `requires_session = true`, a dynamic or
  protocol-manifest declaration, or a forbidden mutation is rejected. Kernel discovery validates
  declarations before dispatch; an invalid or colliding declaration fails ordinary dispatched
  commands with exit 2 (`--version` and `version` run before discovery).
- `STARTUP-1` and `FINISH-1` check the structural rules in-tree, including disabled optional
  tools, protocol manifests and kernel-step collisions. `STARTUP-2` and `FINISH-2` require the
  matching owner README section. `ROUTE-4` and `ROUTE-5` check the numbered AGENTS Start and
  Finish steps.
- The kernel owns `spec` as startup step 40 in `KERNEL_STARTUP_STEPS` (owner
  `tools/README.md#start`). `KERNEL_FINISH_STEPS` is empty: there are no kernel-owned finish
  steps. `check` is a normal root command declared in `tools/check/tool.toml` at startup order 30
  and finish order 10.
- `spec` remains the capability inventory and is unchanged: it has no `startup` or `finish`
  array and no `startup_order` or `finish_order` field. Adding the phases adds no config key, no
  footer, no protocol/STM and no `spec` shape.
- Order metadata belongs to the command's declaring tool; the kernel table owns only kernel
  commands. Canonical tool order and TOML key order do not imply or reorder phase steps.

## Current phase tables

The tables are the human map. Orders come from the manifests and `KERNEL_STARTUP_STEPS`; the
generated views are authoritative and exact-output tests lock them. `check` is the only dual-phase
command in either template.

### Workspace template

**Startup**

| Order | Command | Availability | Owner |
|---:|---|---|---|
| 10 | `state read` | required, always | `tools/state/README.md#start` |
| 15 | `identity read` | optional, enabled only | `tools/identity/README.md#start` |
| 20 | `handbook routes` | required, always | `tools/handbook/README.md#start` |
| 25 | `memory list` | optional, enabled only | `tools/memory/README.md#start` |
| 30 | `check` | required, always | `tools/check/README.md#start` |
| 40 | `spec` | kernel-owned, always | `tools/README.md#start` |
| 50 | `update notice` | required, always | `tools/update/README.md#start` |

**Finish**

| Order | Command | Availability | Owner |
|---:|---|---|---|
| 10 | `check` | required, always | `tools/check/README.md#finish` |
| 20 | `memory check` | optional, enabled only | `tools/memory/README.md#finish` |
| 30 | `identity check` | optional, enabled only | `tools/identity/README.md#finish` |

- **Template default:** `identity` and `memory` ship disabled. Startup is 10 `state read`, 15
  absent, 20 `handbook routes`, 25 absent, 30 `check`, 40 `spec`, 50 `update notice`; finish is
  10 `check`.
- **Enabled local workspace:** when both optional tools are enabled, startup is 10, 15, 20, 25,
  30, 40, 50 (adding `identity read` and `memory list`) and finish is 10, 20, 30 (adding
  `memory check` then `identity check`). Enabling only one adds only that tool's rows. Disabling
  removes them from both views.

### Knowledge template

**Startup**

| Order | Command | Availability | Owner |
|---:|---|---|---|
| 30 | `check` | required, always | `tools/check/README.md#start` |
| 40 | `spec` | kernel-owned, always | `tools/README.md#start` |
| 50 | `update notice` | required, always | `tools/update/README.md#start` |

**Finish**

| Order | Command | Availability | Owner |
|---:|---|---|---|
| 10 | `check` | required, always | `tools/check/README.md#finish` |

The knowledge template has no optional tools, no state or handbook tool, and no kernel finish
step. Its startup is 30 `check`, 40 `spec`, 50 `update notice`; its finish is 10 `check`.

## Tool scan and exclusion rationale

The scan below is the admission review for the current commands. It records why each candidate is
in a phase or deliberately excluded; a new command still goes through the admission tests.

### Workspace template

| Command or group | Phase | Why |
|---|---|---|
| `state read` | Startup 10 | Required, read-only current-work context and hand-off view every session needs before acting. |
| `state fold`, `state check`, state protocol commands | None | `fold` and protocol commands mutate and are task/admin; `state check` is already run by aggregate `check` at both phases. Re-reading views later is a task-triggered read. |
| `handbook routes` | Startup 20 | Required, read-only local-policy routing every session reads before acting. |
| `handbook list`, `check`, `index`, `new`, `archive`, `restore` | None | `list` is a read convenience; `check` runs inside aggregate `check`; the rest mutate and are task/admin. |
| `check` | Startup 30 and Finish 10 | Dual-phase gate: baseline before work and final closure before reporting. Read-only over authored files and records. |
| `update notice` | Startup 50 | Required, read-only in effect apart from its disposable cache; the only required-tool startup command allowed to mutate, writing only `tmp/cache/update/notice.toml`. |
| `update status`, `update download` | None | `status` is an explicit live diagnostic; `download` is explicit admin and mutates. |
| `identity read` | Startup 15 (optional) | Read-only current-lease context when identity is enabled: holder, anonymous or other-session state. |
| `identity check` | Finish 30 (optional) | Read-only card/lease/view validation and closure when identity is enabled. |
| `identity new`, `assume`, `release`, `takeover`, `fold` | None | Mutating task actions or admin; startup never assumes, releases or takes over. |
| `identity list`, `show`, `history` | None | Read conveniences for a specific identity or history window, not unconditional phase obligations. |
| `memory list` | Startup 25 (optional) | Read-only active/retired index read when memory is enabled; startup does not search, cite or record a recall. |
| `memory check` | Finish 20 (optional) | Read-only validation plus pending-recall review for this session when memory is enabled. |
| `memory search`, `use`, `verify`, `reverify`, `revise`, `retire`, `revive`, `index` | None | `search` mutates a recall checklist and requires a session; the lifecycle commands and `index` mutate/task/admin. None may be a phase step. |
| `memory sources` | None | Read convenience; no unconditional need. |
| `host check` | None | Diagnostic/setup verification (and an ephemeral probe); run when host facts matter, not a phase obligation. |
| `tmp list`, `index`, `check`, `scratch`, `cache` | None directly | `list` is a read convenience; `tmp check` runs inside aggregate `check` at both phases; `index`, scratch and cache commands mutate or delete disposable data and are task/admin. |
| `spec` | Startup 40 (kernel) | Kernel-owned enabled-surface inventory every session reads. |

There are no kernel-owned finish steps. Other state, handbook, identity, memory and tmp commands
not named above are task-triggered, read conveniences or mutations and fail admission for the
same reasons. The aggregate `check` at Finish 10 runs the owners' area checks, including state,
handbook, memory and identity checks; that is why the optional tools need no separate area-check
phase beyond their own finish closure check.

### Knowledge template

| Command or group | Phase | Why |
|---|---|---|
| `check` | Startup 30 and Finish 10 | Dual-phase gate: baseline before work and final closure before reporting. Runs `library check` and `figures check` read-only. |
| `update notice` | Startup 50 | Required, advisory; the only required-tool startup command allowed to mutate, writing only `tmp/cache/update/notice.toml`. |
| `update status`, `download` | None | Live diagnostic and mutating admin. |
| `host check` | None | Diagnostic/setup verification with an ephemeral probe; not a phase obligation. |
| `library list` | None | Read convenience; it is not a phase step. |
| `library search` | None | Read-only but task-triggered: a method for answering questions, not an unconditional session phase step. |
| `library new`, `touch`, `verify`, `revise`, `retire`, `restore`, `index` | None | Mutating task actions or admin; the protocol commands cannot carry phase orders. |
| `library check` | None directly | Already run by aggregate `check` at both phases; an area check is not a second phase step. |
| `figures new`, `build`, `list`, `check` | None | `new`/`build` mutate and are task actions; `list` is a read convenience; `figures check` runs inside aggregate `check`. |
| `tmp list`, `index`, `scratch`, `cache` | None | Read convenience and disposable/task mutations. |
| `spec` | Startup 40 (kernel) | Kernel-owned enabled-surface inventory every session reads. |

The knowledge template has no optional tools or state/handbook tool to add optional steps; its
library, figures, tmp and host commands have no phase command. There are no kernel-owned finish
steps, and the fixed knowledge-entry protocol is unchanged.

## Optional participation and closure on the final tree

Optional tools participate only through their own read-only phase rows and only while enabled.
This qualifies the earlier wording in [ADR 0029](../decisions/0029-memory-ranks-by-use-and-records-session-recalls.md)
and [memory-protocol](memory-protocol.md): memory remains optional at enablement and no other skill
owns its review method, but an enabled memory tool contributes the generated `memory list` startup
row and `memory check` finish row. AGENTS carries out those generic rows and reads the memory
owner README; it names memory only in its area map, not in the Start/Finish boot. Enabled identity
similarly contributes `identity read` and `identity check`. Disabled optional tools contribute no
rows and their areas are ignored. The phase rows never search, cite, write, assume, release or
take over; enablement is still not use.

Finish steps are read-only, but an owner `## Finish` procedure may direct a later task-triggered
write: an enabled memory check can surface a pending recall whose resolution is a `memory use`,
checklist tick or `memory index` after `check` at order 10 has already run. Therefore a finish
step or any later action that changes authored files or records invalidates the earlier pass:
rerun `python tools/tools.py finish` before reporting so the final closure gate sees the final
tree. AGENTS owns this general rerun rule; the memory owner README and skill make the write path
explicit. A red finish step is fixed and the finish view rerun, never silently skipped.

## No phase STM

The phases are a trigger and obligation contract, not persistent record state. There is no
phase protocol, phase state machine, transition matrix, event log or phase execution record. The
existing record STMs remain the record contracts (`handbook-page`, state
`task`/`handoff`/`succession`, identity `lease`, `memory-entry`, and the knowledge
`knowledge-entry` protocol); the handoff STM's own supersede event and review check are
[ADR 0052](../decisions/0052-handoffs-are-superseded-explicitly-and-reviewed-on-a-clock.md), not
phase state. Adding or changing a phase step adds no STM and no state/record field.

## Future change procedure

1. **Run the admission tests first.** Name which obligation every enabled session gains and the
   failure it prevents. If the candidate is a task action, mutation, admin/setup step,
   diagnostic, read convenience, reminder or conditional method, do not add it to a phase.
2. **Declare the metadata.** Add `startup_order` or `finish_order` (or both, as two independent
   values) to a static command in the owner's `tool.toml`, using a unique positive integer in that
   phase's namespace and leaving gaps; keep it free of required params and session requirements.
   Ensure finish commands have `mutates = false`; optional-tool startup commands also have
   `mutates = false`; only the documented disposable-cache exception is allowed for a required
   startup command. A kernel-owned step requires editing `KERNEL_STARTUP_STEPS` or
   `KERNEL_FINISH_STEPS`; no kernel finish step exists today.
3. **Write the owner procedure.** Add or update `## Start` or `## Finish` in the owner README,
   including the exact command, when it runs, read-only limits, failure response and any skill
   `Done when` condition. For an optional tool, update `## Enablement` `Effects` and `Verify` (and
   `Disable and roll back`) to name the added/removed phase rows; enabling is not use.
4. **Update the human map and every affected surface.** Update this page's tables, the tools
   README, architecture, root README, concepts/roles and the output-contract examples as
   applicable. The generated views remain authoritative; all prose lists and counts must agree.
   Do not duplicate a stale order table.
5. **Lock it with tests.** Add or update exact-output tests for default, disabled and enabled
   views as relevant, plus the declaration/owner/route checks. Run `python tools/tools.py check`
   and the affected pytest targets.
6. **Do not add a step merely to remind.** Do not add config keys, a footer, a `spec` phase array,
   a phase STM or an automatic harness hook. A reminder belongs in guidance; a conditional
   workflow belongs in its skill or owner README. If the obligation cannot pass the read-only
   and unconditional tests, change the contract deliberately rather than weakening admission.

Changing an order is a manifest edit (or kernel-table edit for a kernel-owned step); it does not
change canonical tool order, TOML key order or config. Adding or removing an optional tool's phase
rows is part of its enablement contract, not a new config switch.
