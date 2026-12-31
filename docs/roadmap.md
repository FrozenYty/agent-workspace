# Roadmap

What is not done yet, in the order it matters. This is intent, not a task list:
live work is in the state area (`python tools/tools.py state read`), and completed reasoning
is in `decisions/`.

## Current — v0.12.1

v0.12.1 is a patch release after the v0.12.0 CI run. It fixes the Windows session-registry read
race exposed by the concurrent `identity assume` journey on Python 3.12 and restores one list
continuation indent in `AGENTS.md`; it changes no identity record, command, schema, view, config
or migration contract:

- `tools/host/host_core.py`: `FileSystem.read_text` and `read_text_strict` retry a transient
  Windows `PermissionError` sharing violation on a regular file for up to two seconds; a directory
  read still fails immediately. A concurrent reader can therefore finish while another process
  atomically replaces `.agents/sessions.md`, instead of returning an internal error. The atomic
  write path keeps its existing two-second replace retry.
- `tests/unit/host/test_host_fs.py` adds the corresponding transient-read regression. The
  identity concurrency test is unchanged and continues to require one winner and one normal
  exit-3 refusal.
- v0.12.0 is the previous release and its tag remains immutable. A v0.12.0 checkout merges the
  template-owned host/test/docs changes, runs `check` and the suite, and copies `VERSION`
  (`v0.12.1`) last; the v0.12.0 one-tenure-log model and the v0.11.1→v0.12.0 migration remain
  current. The template still ships identity disabled.

## Previous release — v0.12.0

v0.12.0 is the one-tenure-log release. It is a breaking identity redesign with no compatibility
reader, converter or legacy directory:

- **One TEN per role.** Each PER card has exactly one tenure record under
  `.agents/identity/tenures/`. `identity new --display "…"` creates the role card and its empty
  TEN record together and prints the PER ID. A missing, duplicate or orphan TEN is a check problem;
  the old event-per-file layout is no longer valid. The record has only `id` and `role`
  frontmatter, the H1 `# Tenure`, one `## Events` section and its generated marker. The display
  name stays on the mutable role card; the H1 is a stable type label rather than a copy of IDs.
- **Events are an append-only role log.** Lines use `- <at> [<session>] <verb>[: <text>]` for
  `assume`, `offer`, `accept`, `withdraw`, `release` and `recover`. The stored event is only the
  fact: actor, verb, required text and time. Holder transitions, offer closure, handoff resolution,
  writer, synthesis, reason and `forced` are derived by replay; `recover` implies `forced`.
  `generation`, event-level IDs and the old 11 event fields are gone: only `id` and `role` remain
  in frontmatter, and verb, actor, text and time live on the line. Line order is authoritative
  within a record, `at` must be non-decreasing and not in the future, and the office matrix,
  derived-office one-role-per-session rule and single-open-offer guard remain.
- **Commands print the role's TEN ID.** `assume`, `offer`, `accept`, `withdraw`, `release` and
  `recover` append to the role's one record and print that same TEN ID on every subsequent event;
  `identity new` still prints the PER ID. There is no new event ID. `identity show` and `identity
  brief` read open offers as `from <session>, handoff <HND>` or `none`; the anonymous brief lists
  the PER ID, persona and offering session.
- **Views are projections.** Active roles and open offers remain PER-ID ordered; `Tenure` is the
  role's TEN ID and `Since` is the current effective event's `at`. Global `history.md` sorts by
  event `at` ascending, then TEN ID ascending, then event line order, and windows by `at`'s local
  date. `identity history <PER>` follows record line order. [ADR 0054](decisions/0054-tenure-is-one-role-log.md)
  records the design and research basis, amends ADR 0053's storage/generation/order clauses, and
  adds the ordering amendment to ADR 0039.
- **Checks and docs move together.** `identity check` enforces pairing, fixed record shape,
  grammar, timestamps, replay and views; aggregate `identity_links` reads `offer` lines inside the
  log and verifies HND existence, protocol and writer. The identity README, persona guidance,
  identity-lifecycle skill, view/output contracts, reference pages, check README and tests are
  updated. The [apply-update guide](how-to/apply-template-update.md) adds the breaking
  v0.11.1→v0.12.0 cutover: keep PER cards, preserve old TEN files only in git history, rebuild one
  `Events` log per role with new TEN IDs, regenerate views and copy `VERSION` last. The template
  still ships identity disabled; the `v0.11.1` and earlier tags are immutable.

## Previous release — v0.11.1

v0.11.1 is the role-card writing-standard patch. It changes documentation and the
identity-lifecycle card reference only; it changes no tool code, schema, command, view, config or
record:

- [tools/identity/README.md](../tools/identity/README.md) and the identity-lifecycle
  `references/card.md` now define how to write an effective persona card. `Owns` states
  role-specific decisions, `Leaves` states boundaries with real recipients, `Voice` states
  observable habits, `Overreach` states observed failures and their correction, and `Anchors`
  states short first-person commitments. The standard sets a 3–5-item, roughly 250–400-word
  target, with weak/strong examples and writing tests; general policy stays in AGENTS/handbook and
  procedure stays in skills/tools.
- Current version examples move to `workspace v0.11.1`. The apply-update guide adds a docs-only
  v0.11.0→v0.11.1 procedure; the template still ships identity disabled. The role card itself
  remains owner-authored and local: this patch documents the standard and does not rewrite
  instance cards or add a card template.
- No record, view, config, cache or schema migration is needed. A v0.11.0 checkout merges the
  template-owned files, runs the gates and copies `VERSION` (`v0.11.1`) last; the existing
  `v0.11.0` and earlier tags are immutable.

## Previous release — v0.11.0

v0.11.0 was the identity roles-and-tenure release (the card-writing standard is in v0.11.1; the
storage model was superseded by the v0.12.0 one-log design above). It replaced the PER card plus LSE lease ledger,
the state-owned SUC succession protocol and takeover with pure role charters, append-only tenure
events, derived office state and read-side routing. It is a breaking identity/state change with no
compatibility layer, converter, legacy archive or automatic record migration; old records remain
only in git history.

- **Role cards are pure charters.** `.agents/identity/roles/PER….md` has only `kind: persona`,
  one H1, an optional italic gloss and six fixed sections (`Role`, `Owns`, `Leaves`, `Voice`,
  `Overreach`, `Anchors`). It has no holder, state, history, generated block, link or version
  field and never grows with tenure. Owner edits take effect immediately; there is no card hash or
  reacceptance ritual.
- **Tenure events are immutable and replayed.** `.agents/identity/tenures/TEN….md` holds one event
  per record with the 13-field canonical order (`id`, `role`, `event`, `generation`, `from`,
  `to`, `offer`, `handoff`, `written_by`, `synthesis`, `reason`, `forced`, `at`) for `assume`,
  `offer`, `accept`, `withdraw`, `release` and `recover`. The office STM is `vacant` (initial),
  `active` and `offered` with no terminal state; TEN ID ascending is the authoritative order, `at`
  is display/audit/history-window data only, and effective events advance generation contiguously.
  One role has at most one holder, one session holds at most one role, and a role has at most one
  open offer. There is no TTL, heartbeat, automatic release or automatic takeover; `recover` is
  the explicit forced path with a reason, `forced: true` and an owner-request boundary.
- **Offers bind work handoffs without owning state.** An `offer` requires an HND ID written by the
  current holder; identity validates the format, and aggregate `check` verifies the handoff exists,
  has protocol `handoff`, and was written by the offer's holder through
  `tools/check/checks/identity_links.py`. State keeps task and handoff only and no longer
  registers succession.
- **Routing and delivery are read-side.** `identity brief` is optional-tool startup step 15: a
  holder receives the complete current charter, adoption instruction and route hints; an anonymous
  session receives only its anonymous state, role/offer overview and no role's charter; a session
  without a binding gets `no-session`. `identity show`, `current.md` (`Active roles` / `Open
  offers`), `history.md` (`Tenures`) and `identity history <PER>` compose facts by PER/TEN ID.
  AGENTS adds one generic Work rule for adopted role charters and a new pure role area description;
  it adds no Start step. Identity has no finish row; aggregate `check` at finish 10 runs
  `identity check`. No plugin, system-prompt hook or harness-specific injection is used; the
  instruction-level delivery still requires a separate manual behavioral acceptance.
- **Breaking cutover.** The [apply-update guide](how-to/apply-template-update.md) owns the
  v0.10.1→v0.11.0 procedure: merge template files, change identity/state prefixes to `PER`/`TEN`
  and `TSK`/`HND`, remove old identity areas and SUC records deliberately (git history preserves
  them), author pure cards, write a first `assume` TEN and regenerate views. The public template
  still ships identity disabled. ADR 0053 records the model and supersedes ADR 0015; related
  accepted ADRs carry amendment banners. The `v0.10.1` and earlier tags are immutable.

## Previous release — v0.10.1

v0.10.1 was the documentation self-sufficiency patch. It made the template's current docs, output
examples and release record describe the workspace only; sibling repositories own their own
versions, releases and contracts. It changed no tool, test, record, config value, view format or
schema:

- [AGENTS.md](../AGENTS.md) states that each repository owns its own documentation and release
  record; family links in the README are pointers, not records to copy.
- [lifecycle](reference/lifecycle.md), [view-format](reference/view-format.md),
  [output-contract](reference/output-contract.md), architecture, roles, concepts, tests/tools
  READMEs and the apply-update guide describe only this workspace and its views. A sibling's
  lifecycle tables, view inventory, exact outputs, commands and current version examples are no
  longer carried here.
- the workspace roadmap records workspace-only releases; historical sibling details are removed
  from its prose, while historical ADRs remain as history. The current-version examples moved to
  `workspace v0.10.1` at that release.
- docs-only: no config, record, state view, identity or memory data, cache or schema migration was
  needed. A v0.10.0 checkout merged the template-owned files, ran the gates and copied `VERSION`
  (`v0.10.1`) last; the existing `v0.10.0` tag is immutable.

## Previous release — v0.10.0

v0.10.0 was the handoff replacement and review release. It made a current handoff replaceable by
an explicit `supersede` event and added a review clock so stale current handoffs fail
`state check` instead of accumulating unnoticed. It added no state, record field, task relation,
view shape, phase step or record/config schema:

- workspace handoff protocol: the states remain `pending`, `acknowledged` and `retired`, and
  `supersede` becomes the third event. From `pending` or `acknowledged` it moves the handoff to
  `retired`, with `resolved_at` equal to the event time and a `supersede: <new-id>` line in the
  generated Events block. A retired handoff has exactly one terminal event (`retire` or
  `supersede`), last in the block, and accepts no later receipt or terminal event. The target must
  be an existing, later handoff and never the record itself; receipts before the terminal event
  remain evidence. The replacement relation lives only in the old record's event: no
  `supersedes` field, task link or new state is added;
- `handoff new --title … --supersedes HND…` is repeatable and is the only writer of that event.
  It validates every named target before writing anything (well-formed, not repeated, exists,
  `pending` or `acknowledged`, ID earlier than the new handoff), then creates the new `pending`
  handoff and appends each `supersede` event and retirement under one state lock. A refused target
  leaves no partial write; unnamed current handoffs stay current, so independent branches coexist
  and nothing is retired or superseded automatically. There is no standalone `supersede` command;
- the protocol manifest gains optional `emits` metadata on a command: handoff `new` declares
  `emits = ["supersede"]`, and `STM-5` accepts a matrix column that names a command, a declared
  emitted event or a subscribed event and requires every declared emitted event to have a column.
  This keeps the STM truthful without adding a fake `supersede` command; the protocol reference
  and its checks cover the metadata shape and both directions;
- `[tools.state].handoff_review_days = 7` is the review window. A current handoff at least that
  many days old, measured from its ID's UTC time, makes `state check` report `BEHAVE-4` and exit 1
  until it is explicitly retired or superseded with a fresh checkpoint. `acknowledge` is a receipt
  and does not reset the clock. No state is written by the check: there is no automatic
  retirement, no `stale` state and no new phase step; the existing aggregate `check` at Startup 30
  and Finish 10 is the gate. A malformed handoff ID timestamp fails `ID-1`, and an invalid setting
  fails `DECL-1` through the handoff module's `config_problems` hook instead of silently skipping
  review. A handoff with no successor action, such as a completed release checkpoint, is retired
  rather than left pending;
- the handoff STM, policy README, state Start/Finish guidance and session-lifecycle skill state the
  matrix, guards, review procedure and triage; [ADR 0052](decisions/0052-handoffs-are-superseded-explicitly-and-reviewed-on-a-clock.md)
  records the decision and amends ADR 0038's lifecycle and ADR 0012's settings note. The reference
  suite covers pending/acknowledged supersede, multi-target replacement, refusal without partial
  writes, invalid replay links and terminal shapes, concurrent replacement, stale review,
  acknowledgement not resetting the clock, retirement and supersession resolving it, and the
  configurable window;
- the [apply-update guide](how-to/apply-template-update.md) has a v0.9→v0.10 procedure: merge the
  template-owned changes, add the optional setting by hand, triage any current handoffs that now
  fail the review clock, fold views and check. Existing records need no rewrite; old handoffs
  without a `supersede` event remain valid history. The workspace README adds its family entry;
  the `v0.9.0` and earlier tags are immutable. `update plan`, multi-channel fallback and
  auto-apply remain deferred.

## Previous release — v0.9.0

This is the historical v0.9.0 record. v0.10.0 added handoff replacement and the review clock;
v0.10.1 made the documentation self-contained; v0.11.0 replaced the identity lease tables with
role/offer and tenure tables (see the v0.11.0 entry above). The generated-view tables, handbook routes `Page`
column and view format described here remain. v0.9.0 was the generated-view format release. It
makes record inventory and index views
consistent Markdown tables and adds a `Page` column to the generated handbook routes. It changes
no state record, identity or memory entry,
handbook page, session registry row, config value or schema:

- [reference/view-format.md](reference/view-format.md) is the normative presentation contract,
  with [ADR 0051](decisions/0051-generated-record-views-are-tables.md) amending the view-line
  presentation of [ADR 0039](decisions/0039-state-views-are-compact-attention-ordered-indexes.md)
  and [ADR 0038](decisions/0038-task-and-handoff-are-independent-protocols.md), and the memory
  view presentation of [ADR 0029](decisions/0029-memory-ranks-by-use-and-records-session-recalls.md).
  It names the families used here: A record inventory/index tables, C stable append-only ledgers,
  D working checklists, E instruction/command views and F machine views;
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
- shared table helpers in the workspace — `lib.table_cell` for plain text (whitespace collapsed,
  raw backslashes then pipes escaped, so a raw `\|` stays one GFM cell, no truncation),
  `lib.table_markup` for preformatted inline Markdown cells, and `lib.table_row` for rows — are
  used by every touched table renderer. IDs, keys, entry names, lease IDs and session IDs are in
  backticks; human titles stay plain; timestamps stay full RFC 3339; counts remain bullets;
  memory views gain no State, verified or citation-count column. Existing ledgers (`memory uses`,
  `.agents/sessions.md`), recall checklists, search/list/help command output and `spec` JSON keep
  their existing schemas and layouts. State view item fields, attention ordering, section order
  and Counts semantics are unchanged;
- the change is render-only: no record field, config key or schema changes, and no data migration
  is required. The owner commands regenerate the views (`state fold`, `identity fold`,
  `memory index`, `handbook index`, `tmp index`).
  The reference suite, owner READMEs, protocol references, state/memory protocol docs, the
  apply-update guide and the views named above are updated; the `v0.8.0` tag is immutable.
  `update plan`, multi-channel fallback and auto-apply remain deferred.

## Previous release — v0.8.0

This is the historical v0.8.0 record. v0.9.0 made record inventory views tables and added the
handbook routes `Page` column; v0.10.0 added handoff replacement and review; v0.10.1 made the
documentation self-contained; v0.11.0 changed identity's startup row to `identity brief` and
removed its finish row (see the v0.11.0 entry above). The two-phase lifecycle, startup view and finish view
described here remain. v0.8.0 was the two-phase lifecycle release. It added the symmetric
Start/Finish boot contract, explicit
`finish_order` metadata, the generated read-only `finish` view and owner README `## Finish`
sections; it changed no state record, handbook page, config value, cache or schema:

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
  20 `memory check`. No kernel finish step exists;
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

This is the historical v0.7.0 record. v0.8.0 added the symmetric finish view, finish metadata,
optional read-only phase steps and the AGENTS Finish step; v0.9.0 added the generated-view
tables; v0.10.0 added handoff replacement and review; v0.10.1 made the documentation
self-contained; v0.11.0 changed identity's phase rows (see the v0.11.0 entry above). The startup view and
handbook route read described here remain.
v0.7.0 was the explicit startup-order release:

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
  `lib.table_cell`/`lib.table_markup`/`lib.table_row` helpers, while recall checklists, stable
  ledgers and command output keep their own layouts and exact headers. A view change updates the
  affected renderer, docs, examples and exact-output tests together and needs no data migration.
- Keep `python tools/tools.py` as the only documented entry; generated views keep
  `workspace` as the internal identifier (ADR 0024).
- Keep handoff currentness honest: current heads stay within `handoff_review_days`, no-follow-up
  checkpoints are retired rather than left current, and a replaced head is closed through
  `handoff new --supersedes`. Add per-handoff deadlines or workstreams only when the review shows
  the need (ADR 0052 revisit conditions).
- Keep identity's role cards pure and tenure replay deterministic: no holder, history or generated
  block returns to a PER card; no second lease/succession ledger, takeover command, compatibility
  reader or plugin injection is added; offers keep binding state handoffs without importing state;
  every check finding and view must be derivable from the record tree.

## Next

- Exercise the `startup`/`finish` views and owner README `## Start`/`## Finish` sections in real
  sessions; decide whether the explicit 10-gap order values need tuning, whether an optional
  phase row is admitted too broadly or too narrowly, or whether a real dependency between steps
  warrants a narrow declared edge.
- Exercise the generated tables in real sessions; decide whether any inventory view needs a new
  column or whether the `view-format.md` revisit conditions (a ledger change, an interactive
  view) are met.
- Exercise the handoff review clock and `--supersedes` in real sessions; decide whether 7 days is
  the right default, whether different continuations need per-handoff deadlines, and whether a
  scheduled review prompt is justified (ADR 0052 revisit conditions).
- Exercise the retry/deadline settings and the success-only `update notice` in real sessions;
  decide whether the default `max_retries = 1`, the 360 s `total_timeout_seconds` ceiling or
  failure reporting needs tuning, whether another attempt or a fallback channel is justified,
  and whether a read-only `update plan` is justified by merge friction.
- Run a manual behavioral acceptance of identity delivery: correct card, no card and wrong card;
  at session start, late in a long session, after context compaction and after a role transfer.
  Predeclare pass criteria for Voice, Owns/Leaves/Overreach decisions and boundary corrections;
  if the correct card is not distinguishable from no card or a wrong card, treat identity delivery
  as ceremony and revise it. This is not a CI gate (ADR 0053).
- Specialize a second host and fix the first friction it exposes.
- Record a live harness/model acceptance of the relay workflow using the manual evaluation
  method; it stays separate from the deterministic e2e and is not a CI gate (ADR 0033).

## Later

- Decide whether the sibling systems named in ADR 0012 reuse this template or keep their own
  checkouts.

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
