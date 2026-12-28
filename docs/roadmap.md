# Roadmap

What is not done yet, in the order it matters. This is intent, not a task list:
live work is in the state area (`python tools/tools.py state read`), and completed reasoning
is in `decisions/`.

## Current — v0.9.0

v0.9.0 is the generated-view format release. It makes record inventory and index views
consistent Markdown tables, names the exceptions and a shared cell grammar, and adds a `Page`
column to the generated handbook routes. It changes no state record, identity or memory entry,
handbook page, session registry row, config value or schema:

- [reference/view-format.md](reference/view-format.md) is the normative presentation contract,
  with [ADR 0051](decisions/0051-generated-record-views-are-tables.md) amending the view-line
  presentation of [ADR 0039](decisions/0039-state-views-are-compact-attention-ordered-indexes.md)
  and [ADR 0038](decisions/0038-task-and-handoff-are-independent-protocols.md), and the memory
  view presentation of [ADR 0029](decisions/0029-memory-ranks-by-use-and-records-session-recalls.md).
  It names six families: A record inventory/index tables, B narrative catalog lists (knowledge
  `contents.md` and `topics/<topic>.md` only), C stable append-only ledgers, D working
  checklists, E instruction/command views and F machine views;
- workspace: `state/current.md` and `state/history.md` render one `| Status | ID | Title | Time |`
  or `| Status | ID | Title | Resolved |` table per nonempty protocol section; `identity/current.md`
  renders `| Identity | Persona | Session | Since |` and `identity/history.md`
  `| Type | Lease | Identity | From → To | At |`; `memory/index.md` renders `| Entry | Kinds |`
  and `memory/retired.md` `| Entry | Kinds | Retired on |`; `handbook/index.md` keeps
  `| ID | Title |` with `- none yet` for an empty status section; `handbook/routes.md` gains
  `| Key | ID | Page | Reach for it when... |`, where `Page` is the code-formatted
  `.agents/handbook/entries/<page_id>/page.md` path; `tmp/index.md` keeps its table with the ID
  in backticks. Empty state omits a section in state/identity, writes no table in memory, and
  writes `- none yet` in handbook/tmp; header-only inventory tables are gone, while the stable
  ledger `memory uses.md` may keep its header without rows. `handbook routes` command output and
  `handbook list` are unchanged;
- knowledge: `vault/library/catalog/index.md` renders `| ID | Title | Verified |`,
  `| ID | Title | Updated |` and `| Topic | Verified entries |`; `terms.md` renders
  `| Alias | Verified entries |`; sections without rows keep `- none yet`. `contents.md` and
  `topics/<topic>.md` stay narrative lists (linked title, summary, date) as an explicit
  exception; `tmp/index.md` gains code IDs, shared escaping and `- none yet`;
- shared table helpers in both templates — `lib.table_cell` for plain text (whitespace collapsed,
  raw backslashes then pipes escaped, so a raw `\|` stays one GFM cell, no truncation),
  `lib.table_markup` for preformatted link/bold cells, and `lib.table_row` for rows — are used
  by every touched table renderer. IDs, keys, entry names, lease IDs and session IDs are in
  backticks; human titles stay plain or linked; timestamps stay full RFC 3339; counts remain
  bullets; memory views gain no State, verified or citation-count column. Existing ledgers
  (`memory uses`, `.agents/sessions.md`, `journal/events.tsv`), recall checklists,
  search/list/help command output and `spec` JSON keep their existing schemas and layouts. State
  view item fields, attention ordering, section order and Counts semantics are unchanged;
- the change is render-only: no record field, journal event, config key or schema changes, and no
  data migration is required. The owner commands regenerate the views (`state fold`,
  `identity fold`, `memory index`, `handbook index`, `tmp index`; knowledge `library index`).
  The reference suite, owner READMEs, protocol references, state/memory protocol docs, the
  apply-update guide and the views named above are updated; the `v0.8.0` tag is immutable.
  `update plan`, multi-channel fallback and auto-apply remain deferred.

## Previous release — v0.8.0

This is the historical v0.8.0 record. v0.9.0 makes record inventory views tables and adds the
handbook routes `Page` column (see Current); the two-phase lifecycle, startup view and finish
view described here remain. v0.8.0 was the two-phase lifecycle release. It added the symmetric
Start/Finish boot contract, explicit `finish_order` metadata, the generated read-only `finish`
view and owner README `## Finish` sections; it changed no state record, handbook page, config
value, cache or schema:

- `startup_order` and `finish_order` are optional positive integers on static `[[commands]]` in
  `tool.toml`, in independent per-phase namespaces unique across tool manifests, disabled
  optional tools and kernel steps; a command may carry both (only `check` does). Every phase
  command has no required params and no required session; finish is strictly read-only, optional
  startup is read-only, and only required `update notice` writes its disposable cache. Dynamic
  and protocol-manifest declarations are rejected. `STARTUP-1`/`STARTUP-2` keep their checks and
  gain the optional-startup mutation rule; new `FINISH-1`/`FINISH-2` validate finish declarations,
  read-only safety and owner `## Finish` sections;
- the kernel exposes the read-only root view `python tools/tools.py finish` alongside `startup`
  and `spec`. Both phase views take no arguments, run no command or handler, print ascending
  steps with order, command, summary and owner pointer, and keep root `--help` tools-only;
  `spec` remains the capability inventory with no `startup`/`finish` array or order fields.
  `check` is the dual-phase gate at startup 30 and finish 10. Workspace default startup is
  unchanged at 10 `state read`, 20 `handbook routes`, 30 `check`, 40 `spec`, 50 `update notice`;
  default finish is 10 `check`. Enabling identity adds read-only startup 15 `identity read` and
  finish 30 `identity check`; enabling memory adds read-only startup 25 `memory list` and finish
  20 `memory check`. Knowledge startup remains 30/40/50 and its finish is 10 `check`. No kernel
  finish step exists;
- `AGENTS.md` Start keeps its fixed three steps and startup role. Finish now begins with the
  generated finish view (`python tools/tools.py finish`), reads each step's owner README
  `## Finish`, carries out steps in ascending order and reports failed finish steps; the old
  hardcoded `Always run check` block is replaced by the order-10 view step. The pytest
  conditions, skill `Done when`, `git status` and three-part report rules remain. `ROUTE-5`
  checks the finish step; `ROUTE-3`/`ROUTE-4` are unchanged;
- the [start and finish lifecycle](reference/lifecycle.md) is the normative guide to phase
  semantics, admission tests, current tables and exclusions: finish is strictly read-only;
  optional startup reads (`identity read`, `memory list`) are read-only; memory/identity
  search, use, write, assume, release, takeover, fold and index are task/admin and never phase
  steps; host/tmp and other state/handbook/update commands are excluded by admission. There is
  no footer, config phase switch, `spec` phase array or phase STM; existing record STMs remain
  ([ADR 0050](decisions/0050-two-phase-lifecycle.md), amending
  [ADR 0049](decisions/0049-explicit-startup-order.md));
- no record, handbook, state, config, cache or schema migration is required from v0.7.0. A v0.7
  checkout merges the template-owned files, follows the two-phase boot, runs the gates and
  copies `VERSION` (`v0.8.0`) last; the existing `v0.7.0` tag is immutable. The reference suite
  gains coverage for the finish view, finish declarations and owner sections, optional phase
  rows and the AGENTS Finish route; all tests remain offline. `update plan`, multi-channel
  fallback and auto-apply remain deferred.

## Previous release — v0.7.0

This is the historical v0.7.0 record. v0.8.0 adds the symmetric finish view, finish metadata,
optional read-only phase steps and the AGENTS Finish step; v0.9.0 adds the generated-view
tables (see Current). The startup view and handbook route read described here remain. v0.7.0
was the explicit startup-order release:

- static manifest commands declare `startup_order` in one global namespace including kernel
  `spec` at 40; the kernel prints the read-only `startup` view ascending with owner pointers,
  and owner READMEs own `## Start` procedures; `ROUTE-4` and the workspace `ROUTE-3` check the
  AGENTS boot and the `handbook routes` startup step 20
  ([ADR 0049](decisions/0049-explicit-startup-order.md));
- `AGENTS.md` Start became a fixed three-step boot, `handbook routes` became a command, `spec`
  stayed the capability inventory, and TOML field-order normalization was withdrawn;
- no config, record, handbook, cache or schema migration was required from v0.6.0.

Earlier releases: v0.6.0 bounded update retries and one invocation deadline; v0.5.0 the tool
output contract and reliable update notice; v0.4.0 the cached notice and explicit timing; v0.3.0
injected root and in-process tests; v0.2.0 required handbook, route reads and version surfaces;
v0.1.x annotated releases, update snapshots and AI-first docs. Tags and decisions are the
record for their detail.

## Ongoing

- Keep the [tool output contract](reference/output-contract.md) and the `v`-prefixed version
  display introduced in v0.5.0 as the interface: every new CLI line follows the contract,
  updates its exact-output test and owner README example, and keeps `check` green at the 75%
  coverage floor.
- Keep update network work bounded by the v0.6.0 retry/deadline contract
  ([ADR 0048](decisions/0048-bound-update-retries-with-an-invocation-deadline.md)): per-attempt
  timeouts stay per attempt, `max_retries` bounds extra attempts per network operation, and one
  `total_timeout_seconds` ceiling covers all network work in the invocation; retries stay silent
  and no fallback channel or backoff is added without evidence.
- Keep generated view presentation under the [view format](reference/view-format.md): new record
  inventory/index views are Family A tables built with the shared
  `lib.table_cell`/`lib.table_markup`/`lib.table_row` helpers, while narrative catalog lists,
  recall checklists, stable ledgers and command output keep their own layouts and exact headers.
  A view change updates both renderers, docs, examples and exact-output tests together and needs
  no data migration.
- Keep `python tools/tools.py` as the only documented entry; generated views keep
  `workspace` as the internal identifier (ADR 0024).

## Next

- Exercise the `startup`/`finish` views and owner README `## Start`/`## Finish` sections in real
  sessions; decide whether the explicit 10-gap order values need tuning, whether an optional
  phase row is admitted too broadly or too narrowly, or whether a real dependency between steps
  warrants a narrow declared edge.
- Exercise the generated tables and the knowledge narrative-list exception in real sessions;
  decide whether any inventory view needs a new column or whether the `view-format.md` revisit
  conditions (a short summary list, a ledger change, an interactive view) are met.
- Exercise the retry/deadline settings and the success-only `update notice` in real sessions;
  decide whether the default `max_retries = 1`, the 360 s `total_timeout_seconds` ceiling or
  failure reporting needs tuning, whether another attempt or a fallback channel is justified,
  and whether a read-only `update plan` is justified by merge friction.
- Specialize a second host and fix the first friction it exposes.
- Record a live harness/model acceptance of the relay workflow using the manual evaluation
  method; it stays separate from the deterministic e2e and is not a CI gate (ADR 0033).

## Later

- Decide whether the sibling systems named in ADR 0012 (agent-knowledge and
  agent-papers) reuse this template or keep their own checkouts.

## Not planned

- A Python package or console script. This repository is a workbench, not a
  distribution; `pyproject.toml` is not part of the current design.
- A launcher, root wrapper or global short command. The entry is
  `python tools/tools.py`; a short name is a user's shell alias, not a repository
  artifact.
- A separate DSH host adapter. The DSH instance already runs on the base host
  through `[host].session_env`; a new host port is added only when the base
  ports cannot express an operation.
- A shared engine for the sibling systems. The template plus an independent
  checkout-run instance is the current unit.
- A tutorial: the readers are agents and one owner, not a class of learners.
- A changelog: tags and git history are the record; GitHub Release notes are optional, not a
  maintained document.
