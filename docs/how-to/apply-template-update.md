# Apply a template update

This is the Agent-owned procedure for moving a specialization to a newer template release. The
`update` tool reports, prints a cached notice and downloads; it never merges, applies, commits
or touches workspace records. Read `tools/update/README.md` for the release and cache contract.

**Owner shortcut:** ask your AI assistant: "Check for a template update and apply it if
appropriate; follow `docs/how-to/apply-template-update.md`." The assistant owns the steps below;
the owner decides whether to take a pre-release or a release that needs conflict resolution.

## Before you start

- Read `AGENTS.md`, the current state view, `tools/update/README.md` and, for vocabulary,
  [workspace concepts](../reference/concepts.md).
- `update status`, `update notice` and `update download` require `git` on `PATH` and network
  access to the configured template source; `check` remains offline. `update notice` is only a
  cached reminder and writes `tmp/cache/update/notice.toml`; it never downloads or applies.
- Failed network git attempts (including timeouts) are retried silently within `max_retries`
  and one shared `total_timeout_seconds` deadline for the invocation. Configuration,
  local-version, missing-`git`, missing annotated release tag and clone-validation errors are
  not retried and are reported on the first invocation. A failed network check is reported only
  after those retryable attempts or the shared deadline are exhausted; a deadline stop is
  `network operation timed out after <N>s` (notice category `network timeout`).
- Have a clean or understood working tree. Do not start a merge over unrelated edits.
- Run `python tools/tools.py update status`. It is read-only and tells you local and latest
  versions. Update releases may be pre-releases; compare the versions and decide whether the
  owner wants this one.
- The `update notice` startup step (order 50; [its owner README `## Start`](../../tools/update/README.md#start)
  owns the response) is a cached hint, not the live answer. A known update prints from cache
  even after `notice_ttl_hours` until the local version changes; an up-to-date observation may be
  refreshed at most that old. Failed network attempts are retried silently first; a
  configuration, local-version, missing-`git` or missing-annotated-release-tag error prints
  `update: check failed (...)` on stderr and exits 2 immediately on the first invocation. If
  retryable network attempts or the shared deadline are exhausted, it also prints that line and
  exits 2; the check did not complete — do not read it as up to date. Continue with `update
  status` for the live answer and raw details (stderr, exit 2) only when the owner asks for
  details or requests this update procedure; a Start-time Agent does not run it automatically.
- If status says `up to date` or `local version is ahead`, there is nothing to download.
- The finish view is the closure checklist. `python tools/tools.py finish` includes `check` at
  order 10 and any enabled optional closure checks; carry out its steps in ascending order and
  follow each owner README `## Finish` before reporting. `check` always runs as that first step.

## Download the snapshots

```text
python tools/tools.py update download
```

The bundle for a target release is:

```text
tmp/cache/update/<target-release>/
  update.toml
  from/       # the template at your local VERSION
  to/         # the template at the target VERSION
```

`update.toml` records the versions and commits, the releases crossed, changed paths and this
guide. `from/` and `to/` are pristine template snapshots, not your workspace. Your local
checkout is the third tree. No downloaded template code is executed.

Network attempts for `update status` and `update download` are retried silently up to
`max_retries` extra attempts within the one `total_timeout_seconds` deadline; download's
`ls-remote`, both clones and all their retries share that deadline. A failed/partial clone is
removed before its retry; a successful first clone is kept, and commit/VERSION validation runs
once after a successful clone (not retried).

The bundle is cached data. Running `update download` again replaces that target directory only;
other target directories remain. `python tools/tools.py tmp cache clean update` removes the
whole update cache when you are finished. Leaving old target directories is harmless.

## Ownership

Use the local, `from/` and `to/` trees to decide every conflict. A path belongs to one category:

| Category | Paths | Rule |
|---|---|---|
| template-owned | `tools/`, `tests/`, `docs/`, `.agents/skills/`, `.github/`, `README.md`, `AGENTS.md`, `LICENSE`, `.gitattributes`, `pytest.ini`, `VERSION` | Take `to/` changes; re-apply local template edits intentionally. `VERSION` is copied last. |
| instance-owned | `config.toml`, `.agents/state/entries/`, `.agents/handbook/` (pages, user files and its generated index/routes), optional areas (`.agents/identity/`, `.agents/memory/`), `.agents/sessions.md`, `tmp/` | Never copy over. Merge `config.toml` by hand; keep local records and settings. |
| generated | state views such as `.agents/state/current.md` and `history.md`, tool indexes/views | Do not merge or hand-edit. Regenerate with the owning command. |
| local-only | files that exist only because this instance added them | Keep them; take `to/` only if it adds the same path. |

`.agents/state/README.md` and other policy pages under `docs/` are template-owned, but if this
instance deliberately edited one, treat it as a conflict and merge it by hand. Do not copy a
template README over a locally owned decision without reading it.

A template change may make an optional tool required and retire its enablement switch (ADR 0043
did this for handbook). Remove the legacy `[tools.<name>] enabled` block from local `config.toml`;
keep the existing area, pages and files, and treat its generated views as generated and
instance-owned. Do not copy an empty area from `to/` over authored pages. The required tool's
check now always runs; an existing empty or absent area stays valid.

## Migrate v0.12.0 to v0.12.1

v0.12.1 is a host reliability patch. It retries transient Windows sharing violations when reading
a regular text file, fixing a concurrent session-registry read race in the identity concurrency
journey, and restores the list continuation indent of the version-surface line in `AGENTS.md`. It
changes no identity record, command, schema, view, config, cache or migration contract:

1. **Merge the template-owned changes.** Take the `to/` versions of `tools/host/host_core.py`,
   `tools/host/README.md`, `tests/unit/host/test_host_fs.py`, `AGENTS.md`, the updated docs,
   roadmap and this guide. Keep local `config.toml`, all state/handbook/memory/identity records,
   generated views, sessions and caches.
2. **Change no data or configuration.** The v0.12.0 tenure records, events and views remain valid
   exactly as written. There is no converter, rebuild or fold required for the patch.
3. **Verify the patch.** Run `python tools/tools.py check` and the full parallel suite
   (`python -B -m pytest -q -n 8`) because host code changed; the workspace `finish` view remains
   the closure gate.
4. **Update the version last.** Copy `to/VERSION` (`v0.12.1`) only after the merge and gates
   pass; `--version` and `spec.version` then report `workspace v0.12.1`. Existing tags, including
   `v0.12.0` and earlier, stay immutable.

## Migrate v0.11.1 to v0.12.0

v0.12.0 is the one-tenure-log identity release. It is a **breaking record-model change with no
compatibility reader, converter or legacy archive**. Role cards (`PER…`) stay pure charters and
keep their IDs. The old event-per-file tenure layout is no longer valid: each role must have one
TEN record under `.agents/identity/tenures/`, with its complete history in an append-only
`Events` log. Old TEN files survive only in git history; their TEN IDs are retired.

1. **Merge the template-owned changes.** Take the `to/` versions of `tools/`, `tests/`, `docs/`,
   `.agents/skills/`, `README.md`, `AGENTS.md` and other template-owned files, including the
   rewritten identity engine, protocol, STM, views and README, the updated
   `tools/check/checks/identity_links.py`, the identity-lifecycle skill and card reference, the
   updated view/output contracts and reference pages, and
   [ADR 0054](../decisions/0054-tenure-is-one-role-log.md) with its amendment banners on ADR 0053
   and ADR 0039. Keep local `config.toml`, role cards, state/handoff/memory records, handbook
   pages, the session registry and caches. Do not copy a template area over local records.
2. **Keep configuration and prefixes.** `[ids.prefixes.identity]` already uses `PER` and `TEN`,
   and `[tools.identity]` keeps the owner's `enabled` and `history_days` settings. There is no new
   setting or cache schema. The identity protocol now declares only `id` and `role` plus
   `event_log = "Events"`; no state protocol changes.
3. **Cut over identity data deliberately.** Deleting and rebuilding tenure records requires
   **explicit owner approval** in addition to the update request; do not infer that approval from
   this guide or the design decision.
   - **Preserve evidence first.** Ensure the current tree, including the old TEN files and views,
     is committed so git history holds the full audit trail. Record each role's old state
     (`identity list` or `identity brief`) and its event lines (`identity history <PER>`) before
     deleting anything. There is no converter or archive directory.
   - **Remove the old tenure layout.** Under explicit approval, delete every old
     `.agents/identity/tenures/TEN….md` event file and the old generated `current.md` and
     `history.md`. Keep every `.agents/identity/roles/PER….md` card and its PER ID unchanged.
     Do not create `entries/`, `leases/` or any other legacy directory.
   - **Create one new TEN record per card.** Allocate a fresh, unused TEN ID for each role (for
     example `TEN` + the current UTC `YYYYMMDDTHHMMSSZ` + four Crockford characters) and write
     `.agents/identity/tenures/<TEN>.md`:

     ```markdown
     ---
     id: TEN…
     role: PER…
     ---

     # Tenure

     ## Events
     <!-- generated by tools/identity; do not edit -->
     ```

     If a role's card is new, use `identity new --display "…"` instead: it creates both the card
     and its empty TEN record and prints the PER ID. Do not call `identity new` for a role whose
     PER card already exists; that would create a second role.
   - **Rebuild each role's Events log in the old authoritative order.** Sort that role's old
     event files by old TEN ID ascending, then translate each event into one line in the new
     record, preserving its original actor session and `at` when valid. Drop all derived fields
     and generation; do not copy old TEN IDs into the log. The old events map to the new grammar
     as follows:

     | Old event | New line |
     |---|---|
     | `assume` (actor `written_by`) | `- <at> [<session>] assume` |
     | `offer` | `- <at> [<session>] offer: <HND>` |
     | `accept` | `- <at> [<session>] accept: <synthesis>` |
     | `withdraw` | `- <at> [<session>] withdraw: <reason>` |
     | `release` | `- <at> [<session>] release: <reason>` |
     | `recover` | `- <at> [<session>] recover: <reason>` |

     The actor is the old `written_by` session. `from`, `to`, `offer`, `handoff`, `synthesis`,
     `reason` and `forced` are re-derived by replay; `forced` is implied by `recover`. Use the
     event's original `at` values in line order, which must remain non-decreasing and not in the
     future. If old wall-clock times went backwards within a role, keep line order and record a
     non-decreasing cutover timestamp (the actual migrated audit time) rather than reordering
     history or inventing a false earlier event. Old TEN IDs are not event IDs and are not reused;
     event references are `(new TEN ID, line ordinal)`.
   - **Regenerate, do not merge views.** Run `identity fold` to write fresh `current.md` and
     `history.md` from the new records. Compare `identity list` with the pre-cutover state: the
     same roles must be `active`/`offered`/`vacant` with the same holders, and global history now
     follows `at`, then TEN ID, then line order. If identity remains disabled, do not author roles
     or run identity commands; old records are ignored while disabled but are not valid if
     identity is later enabled, so remove and rebuild them only under the same explicit approval.
   - **Local example.** A checkout with five roles and seven old event files (five assumes plus
     two releases) rebuilds five TEN records: one `assume` for each active role, and
     `assume` + `release` for each vacant role. Cards and PER IDs stay; old TEN IDs disappear;
     the three active holders and two vacant roles stay unchanged.
4. **Verify the cutover.** Run `identity check`, `state check` and `check`; all must exit 0
   when identity is enabled. Confirm `identity list` shows the expected states, `identity brief`
   routes holders and anonymous sessions correctly, `startup` still shows `identity brief` at 15,
   and `finish` has no identity row. This release changes tool code and tests, so run the full
   parallel suite on the merged checkout: `python -B -m pytest -q -n 8`. If identity remains
   disabled, `startup` has no identity row and identity commands are unavailable; do not list
   them as gates, but still run `check` and the suite.
5. **Update the version last.** Copy `to/VERSION` (`v0.12.0`) only after the cutover and gates
   pass; `--version` and `spec.version` then report `workspace v0.12.0`. Do not bump `VERSION`
   over a half-migrated tree. Existing tags, including `v0.11.1` and earlier, stay immutable.

## Migrate v0.11.0 to v0.11.1

v0.11.1 is the role-card writing-standard patch. It changes documentation and the skill card
reference only; it changes no tool code, schema, command, view, config or record:

1. **Merge the template-owned changes.** Take the `to/` versions of `tools/identity/README.md`,
   `tools/identity/kinds/persona/README.md`,
   `.agents/skills/identity-lifecycle/references/card.md`, the updated docs, roadmap, version
   examples and this guide. Keep local `config.toml`, role cards, tenure events, state records,
   handbook pages, memory data, sessions and caches.
2. **Change no data or configuration.** The card schema and check are unchanged; existing local
   cards remain valid and are not rewritten automatically. When revising a card, follow the new
   writing standard rather than adding history or procedures to it.
3. **Check.** Run `python tools/tools.py check` and confirm it exits 0. This is a docs/skill-only
   merge: finish's order-10 check is the gate; full pytest is not required for a clean
   template-owned merge.
4. **Update the version last.** Copy `to/VERSION` (`v0.11.1`) only after the merge and check pass;
   `--version` and `spec.version` then report `workspace v0.11.1`. Existing tags, including
   `v0.11.0` and earlier, stay immutable.

## Migrate v0.10.1 to v0.11.0

v0.11.0 is the identity roles-and-tenure release. It replaces the lease ledger and state-owned
succession protocol with pure role charters (`PER…` cards under `.agents/identity/roles/`),
append-only tenure events (`TEN…` under `.agents/identity/tenures/`) and read-side routing.
`identity brief` becomes startup step 15; identity has no finish row; aggregate `check` still
runs `identity check` and gains the offer-to-handoff cross-check. State keeps only task and
handoff. This is a breaking model change with **no compatibility layer, converter, legacy archive
or automatic record migration**: old LSE/SUC records are not read or carried forward, and only
git history preserves them.

1. **Merge the template-owned changes.** Take the `to/` versions of the template-owned changes in
   `tools/`, `tests/`, `docs/`, `.agents/skills/` (including `identity-lifecycle`,
   `session-lifecycle` and `state-transition-matrix`), `.agents/state/README.md`, `AGENTS.md`,
   `README.md` and other changed root template files, including the new role/tenure protocol and
   STM, the removed state succession protocol, `tools/check/checks/identity_links.py`, the updated
   lifecycle/view formats and [ADR 0053](../decisions/0053-roles-hold-tenure-events.md). Keep
   local `config.toml` (merge it in step 2), state task/handoff records, handbook pages, memory
   data, session registry and caches. Do not copy a template area over local records.
2. **Merge `config.toml` by hand.** Remove `SUC` from `[ids.prefixes.state]`, replace `LSE` with
   `TEN` under `[ids.prefixes.identity]`, and keep every local host, optional-tool and update
   setting:

   ```toml
   [ids.prefixes.state]
   TSK = "task"
   HND = "handoff"

   [ids.prefixes.identity]
   PER = "persona"
   TEN = "tenure"
   ```

   Keep `[tools.identity]` as the owner configured it (`enabled` and `history_days`). Identity no
   longer registers the state succession protocol, so enabling or disabling it requires no
   `state fold`/`state check` for a protocol change.
3. **Cut over old identity/SUC data deliberately.** Old `.agents/identity/entries/`, `leases/`
   and old `current.md`/`history.md` are not valid in the new model; old `SUC…` records under
   `.agents/state/entries/` name a protocol that no longer exists. Deleting and rebuilding these
   records requires **explicit owner approval** in addition to the update request; do not infer
   that approval from this guide or from the design decision:
   - Before deleting anything, ensure any records that matter as audit evidence are committed in
     git; there is no legacy directory or converter.
   - After approval, delete the old identity area contents (`entries/`, `leases/`, old
     `current.md`/`history.md`) and every `.agents/state/entries/SUC…md` record. Keep task and
     handoff records; triage any prose or links that referred to a succession so the surviving
     records still make sense.
   - If identity is enabled (or the owner explicitly chooses to enable it), author each role to
     keep as a pure `.agents/identity/roles/PER….md` charter. You may keep an existing PER ID for
     continuity; the card has no holder, state, tenure history or generated block. Create new
     roles with `identity new --display "…"` only when the owner asks for a new role, following the
     identity-lifecycle skill and its card reference. With the intended holder's session binding
     set, run `identity assume <PER>` to write the first `assume` TEN at generation 1 with
     `from: null` (or leave the role vacant); old lease history is not converted into fabricated
     tenure events. Run `identity fold` to create the new `current.md` and `history.md`.
     If identity remains disabled, do not author roles and do not run identity commands.
   - Run `state fold` to refresh state views without successions.
4. **Verify the cutover.** Run `state check` and `check`; both must exit 0. If identity is
   enabled, also run `identity check` and expect 0: `startup` must show `identity brief` at 15,
   `finish` must have no identity row, a holder's brief must print the full charter and adoption
   instruction, and an anonymous session must see no other role's charter. If identity remains
   disabled, `startup` has no identity row and identity commands are unavailable; do not list them
   as required gates. In all cases, no `entries/`, `leases/` or `SUC…` files remain. This release
   changes tool code and tests: run the full parallel suite on the merged checkout before
   declaring the update complete: `python -B -m pytest -q -n 8`.
5. **Update the version last.** Copy `to/VERSION` (`v0.11.0`) only after the cutover and gates
   pass; `--version` and `spec.version` then report `workspace v0.11.0`. Do not bump `VERSION`
   over a half-migrated tree; if the cutover is not complete, stay on the old checkout or finish
   the deliberate cutover before bumping. Existing tags, including `v0.10.1`, stay immutable.

## Migrate v0.10.0 to v0.10.1

v0.10.1 is the documentation self-sufficiency patch. It makes workspace current docs, output
examples and release record describe the workspace only; sibling repositories own their own
versions, releases and contracts. It changes no tool, test, record, config value, view format or
schema:

1. **Merge the template-owned changes.** Take the `to/` versions of `AGENTS.md`, `README.md`,
   `docs/`, `tools/README.md`, `tools/update/README.md` and `tests/README.md`, including the
   self-contained lifecycle/view-format/output-contract docs, the workspace-only roadmap and the
   updated current-version examples. Keep local `config.toml`, records, handbook pages, the
   session registry, optional data and caches.
2. **Change no configuration or data.** There is no new setting, record field, protocol, schema
   or cache change; no record, view or data migration is required.
3. **Check.** Run `python tools/tools.py check` and confirm it exits 0. This release changes no
   generated view format.
4. **Update the version last.** Copy `to/VERSION` (`v0.10.1`) only after the merge and gates
   pass; `--version` and `spec.version` then report `workspace v0.10.1`.

The migrations below are historical records for earlier releases; apply them in order only if
your checkout is older than the version they start from.

## Migrate v0.9 to v0.10

v0.10.0 is the handoff replacement and review release. It adds a `supersede` terminal event,
`handoff new --supersedes HND…` and the `[tools.state].handoff_review_days` review clock; it adds
no state, record field, task relation, view shape or record/config schema:

1. **Merge the template-owned changes.** Take the `to/` versions of the template-owned changes in
   `tools/`, `tests/`, `docs/`, `.agents/skills/`, `README.md` and `AGENTS.md`, including the
   handoff protocol module/STM/README, command `emits` metadata and the `STM-5` acceptance of
   emitted events, the optional `config_problems` protocol hook and its state-protocol reference,
   state Start guidance, session-lifecycle skill,
   [ADR 0052](../decisions/0052-handoffs-are-superseded-explicitly-and-reviewed-on-a-clock.md)
   and its amendments, the configuration reference and the updated roadmap. Keep local
   `config.toml`, records, handbook pages, the session registry, optional data and caches.
2. **Merge `config.toml` by hand.** Add `handoff_review_days = 7` under `[tools.state]` beside
   `history_days`; keep local host, optional-tool and update settings. A config without the key
   still runs with the default of 7 days, so this setting is tunable, not a data migration. It must
   be a positive integer; an invalid value fails `state check`.
3. **Triage current handoffs.** A `pending` or `acknowledged` handoff at least
   `handoff_review_days` old now makes `check` fail with `BEHAVE-4`; the upgrade does not retire
   or rewrite anything automatically. Run `python tools/tools.py state read current` and close
   each current handoff explicitly:
   - if it has no successor action (for example a completed release checkpoint), retire it:
     `python tools/tools.py state handoff retire HND… --reason "release complete; no successor action"`;
   - if the work continues, write a fresh checkpoint and replace the old head:
     `python tools/tools.py state handoff new --title "…" --supersedes HND…` (repeat
     `--supersedes` for several current heads). The new handoff is `pending`; each named old
     handoff becomes `retired` with a `supersede: <new-id>` event and `resolved_at` at that event
     time. `acknowledge` is a receipt and does not reset the review clock.
   Do not edit an old handoff's ID, state or Events block, and do not delete records; the old head
   remains in history and its terminal event is the replacement record.
4. **Regenerate views and check.** Run `python tools/tools.py state fold`, then
   `python tools/tools.py check`. Existing records need no rewrite: old handoffs without a
   `supersede` event remain valid history, and the new event is written only on a new replacement.
5. **Update the version last.** Copy `to/VERSION` (`v0.10.0`) only after the merge and gates pass;
   `--version` and `spec.version` then report `workspace v0.10.0`.

## Migrate v0.8 to v0.9

v0.9.0 is the generated-view format release. It turns record inventory and index views into
consistent Markdown tables under the [view format](../reference/view-format.md) and adds a `Page`
column to the generated handbook routes; it changes no state record, identity or memory entry,
handbook page, session registry row, config value or schema:

1. **Merge the template-owned changes.** Take the `to/` versions of the template-owned changes in
   `tools/`, `tests/`, `docs/`, `README.md` and `AGENTS.md`, including the renderer and
   shared `lib.table_cell`/`lib.table_markup`/`lib.table_row` changes, the new
   [view format](../reference/view-format.md),
   [ADR 0051](../decisions/0051-generated-record-views-are-tables.md) and its amendment
   banners, the updated owner READMEs and protocol references, and the updated AGENTS Work
   pointer. Keep local `config.toml`, records, handbook pages, the session registry,
   memory/identity data and caches; none is migrated.
2. **Change no configuration or data.** There is no new or changed `[tools.*]` setting, state
   field, protocol field, event, handbook frontmatter field, ledger schema or cache schema. Do
   not edit records, `.agents/sessions.md`, `uses.md` or any ledger to fit a view; the renderers
   read the same records as before.
3. **Regenerate the generated views.** Run the owning commands; do not copy generated files from
   `to/` and do not hand-edit them:

   ```text
   python tools/tools.py state fold
   python tools/tools.py identity fold      # only when identity is enabled
   python tools/tools.py memory index       # only when memory is enabled
   python tools/tools.py handbook index     # only when the handbook area exists
   python tools/tools.py tmp index
   ```

   `state/current.md` and `state/history.md` now have one `| Status | ID | Title | Time |` or
   `| Status | ID | Title | Resolved |` table per nonempty protocol section; identity has the
   `Active leases` and `Leases` tables; memory `index.md`/`retired.md` have `| Entry | Kinds |`
   and `| Entry | Kinds | Retired on |` (no table when empty); `tmp/index.md` keeps its table
   with the ID in backticks and `- none yet` when empty; `handbook/index.md` uses `- none yet`
   for an empty status section. Empty state and identity sections are omitted, and a view with no
   rows has no table. `handbook routes` now has a `Page` column carrying
   `.agents/handbook/entries/<page_id>/page.md`; the `handbook routes` command output and
   `handbook list` are unchanged. Every view keeps its existing order and counts.
4. **Check the new surface.** `python tools/tools.py check` validates the regenerated views
   against fresh renders and must exit 0. The reference suite and exact-output tests were updated
   for the tables; run the affected tool tests. No record, config, ledger or schema migration is
   required.
5. **Update the version last.** Copy `to/VERSION` (`v0.9.0`) only after the merge and gates
   pass; `--version` and `spec.version` then report `workspace v0.9.0`.

## Migrate v0.7 to v0.8

v0.8.0 is the two-phase lifecycle release. It adds the symmetric `finish` view, explicit
`finish_order` metadata, read-only optional phase steps and owner README `## Finish` sections.
It changes no configuration, state records, handbook data, caches or schemas:

1. **Merge the template-owned changes.** Take the `to/` versions of the template-owned changes in
   `tools/`, `tests/`, `docs/`, `README.md` and `AGENTS.md`, including the kernel/view changes,
   `finish_order` declarations, `startup_order` on the optional tools, the
   [start and finish lifecycle](../reference/lifecycle.md),
   [ADR 0050](../decisions/0050-two-phase-lifecycle.md), the updated AGENTS Start and new Finish
   steps, the owner README `## Start`/`## Finish` sections and the updated maps. Keep local
   `config.toml`, records, handbook pages and caches; none is migrated.
2. **Change no configuration or data.** `startup_order` and `finish_order` are command metadata
   in `tools/*/tool.toml`; the kernel-owned `spec` step stays in `KERNEL_STARTUP_STEPS` and
   there is no kernel finish step. There is no new `[tools.*]` setting, footer, phase STM, state
   field, cache field or data migration. Existing `[tools.update]` settings and field order
   stay as they are; do not reorder TOML keys.
3. **Follow the two-phase boot and owner READMEs.** Default startup is unchanged: 10
   `state read`, 20 `handbook routes`, 30 `check`, 40 `spec`, 50 `update notice`. Default finish
   is 10 `check`. If identity is enabled, startup adds 15 `identity read` and finish adds 30
   `identity check`; if memory is enabled, startup adds 25 `memory list` and finish adds 20
   `memory check`. AGENTS Start keeps its fixed three steps; AGENTS Finish begins with
   `python tools/tools.py finish` and reads each step's owner README `## Finish`. Finish is
   strictly read-only and optional startup is read-only; `update notice` remains the only
   required mutating startup step and writes only its disposable cache. Read the
   [start and finish lifecycle](../reference/lifecycle.md) for admission and the full tables.
4. **Check the new surface.** `spec` is unchanged: it remains the capability inventory with no
   `startup`/`finish` array and no `startup_order`/`finish_order` field; root `--help` still
   lists tools only. `python tools/tools.py check` validates startup and finish declarations
   (`STARTUP-1`/`FINISH-1`, including optional-startup and finish read-only rules, protocol-
   manifest rejection and kernel-step collisions), owner `## Start`/`## Finish` sections
   (`STARTUP-2`/`FINISH-2`), the AGENTS Start/Finish steps (`ROUTE-4`, `ROUTE-5`) and the workspace
   handbook-route rule (`ROUTE-3`); it must exit 0. No record, cache, config or schema migration is
   needed.
5. **Update the version last.** Copy `to/VERSION` (`v0.8.0`) only after the merge and gates
   pass; `--version` and `spec.version` then report `workspace v0.8.0`.

## Migrate v0.6 to v0.7

v0.7.0 is the explicit startup-order release. It adds the generated startup view and boot
contract, the `handbook routes` command and startup declarations on existing commands; it does
not change configuration, state records, handbook data, caches or schemas:

1. **Merge the template-owned changes.** Take the `to/` versions of the template-owned changes
   in `tools/`, `tests/`, `docs/`, `README.md` and `AGENTS.md`, including the startup-order
   kernel/view, the new `handbook routes` command and `startup_order` declarations,
   [ADR 0049](../decisions/0049-explicit-startup-order.md), the three-step AGENTS Start and the
   owner document `## Start` sections (tool READMEs plus `tools/README.md` for `spec`). Keep
   local `config.toml`, records, handbook pages and caches; none is migrated.
2. **Change no configuration.** `startup_order` is command metadata in `tools/*/tool.toml`, and
   the kernel-owned `spec` step lives in a kernel table; there is no new `[tools.*]` setting, no
   new cache field and no config migration. Existing `[tools.update]` settings and field order
   stay as they are.
3. **Follow the new boot and owner READMEs.** `python tools/tools.py startup` prints the steps
   in ascending order: 10 `state read`, 20 `handbook routes`, 30 `check`, 40 `spec`, 50
   `update notice`. AGENTS Start keeps only the generic boot and the owner README rule;
   `state`, `handbook`, `check` and `update` READMEs own their `## Start`, and `tools/README.md`
   owns the kernel `spec` step's `## Start`. The update-notice response rules (ask before
   inspecting or applying, report a failed check, never auto-run `update status`) live in the
   update README; AGENTS keeps the generic failed-step rule. `handbook routes` is read-only and
   reads live pages; `routes.md` remains a generated view.
4. **Check the new surface.** `spec` is unchanged: it remains the capability inventory with no
   `startup` array or `startup_order` field. `python tools/tools.py check` validates startup
   declarations (`STARTUP-1`, including protocol-manifest rejection and kernel-step collisions),
   tool and kernel-step owner `## Start` sections (`STARTUP-2`), and the AGENTS Start (`ROUTE-4`)
   plus the handbook-route rule (`ROUTE-3`); it must exit 0. Kernel discovery also rejects duplicate static command paths
   within one tool. No TOML field reordering is required — key order is not normative — and no
   record, cache or schema migration is needed.
5. **Update the version last.** Copy `to/VERSION` (`v0.7.0`) only after the merge and gates
   pass; `--version` and `spec.version` then report `workspace v0.7.0`.

## Migrate v0.5 to v0.6

v0.6.0 is the update retry and invocation-deadline release. It changes update network timing and
configuration, not workspace records:

1. **Merge the template-owned changes.** Take the `to/` versions of the template-owned `tools/`,
   `tests/`, `docs/`, `.agents/skills/`, `.github/`, `README.md` and `AGENTS.md` changes,
   including the retry/deadline code, [ADR 0048](../decisions/0048-bound-update-retries-with-an-invocation-deadline.md),
   this guide and the updated docs. No record, state view, notice cache or snapshot layout
   changes.
2. **Add the two new `[tools.update]` fields in order.** After `git_timeout_seconds` in
   `[tools.update]`, add:

   ```toml
   max_retries = 1
   total_timeout_seconds = 360
   ```

   `max_retries` is an integer from 0 to 10: the maximum extra attempts after the first per
   network operation; 0 disables retries. `total_timeout_seconds` is a positive integer: one
   wall-clock ceiling shared by all network work in one update invocation. Keep your `source`
   and the existing `notice`, `notice_ttl_hours`, `notice_timeout_seconds` and
   `git_timeout_seconds`; `notice_retry_minutes` stays removed and ignored if an old local
   config still carries it. An old config without the two new keys still works and uses the
   code defaults `max_retries = 1` and `total_timeout_seconds = 360`.
3. **Keep caches and data.** The schema-2 notice cache, downloaded snapshots and `update.toml`
   are unchanged; no cache cleanup, schema migration or record migration is needed.
4. **Check the new timing.** `check` validates all fields offline. Per-attempt timeouts are
   unchanged; any failed network attempt (including a timeout) is retryable, and a fixed 1 s
   silent pause precedes each retry. Each attempt gets `min(per-attempt timeout, remaining
   budget)`, and raising `max_retries` never raises the total ceiling. For the old single-attempt
   bound, set `max_retries = 0` (the shared deadline still applies). A deadline stop is
   `network operation timed out after <N>s` on stderr, exit 2 (notice category
   `network timeout`); `update notice` still writes no cache on failure, and the Start
   instruction still does not auto-run `update status`.

## Migrate v0.4 to v0.5

The v0.5.0 output-contract release changes CLI output and the notice cache, not records or data.
Merge the template-owned files; merge `config.toml` by hand and remove the retired
`notice_retry_minutes` from `[tools.update]` (an old config with it still works; the field is
ignored). Keep `notice`, `notice_ttl_hours`, `notice_timeout_seconds` and
`git_timeout_seconds`. An old schema-1 notice cache is disposable: it is ignored and refreshed on
the next successful check. No record or state view needs migration; `VERSION`
changes last as usual. See [ADR 0047](../decisions/0047-adopt-a-tool-output-contract.md) and the
[tool output contract](../reference/output-contract.md).

## Merge

1. Read `update.toml` and compare `from/` with `to/` to see what the template changed:

   ```text
   git diff --no-index tmp/cache/update/v0.12.1/from tmp/cache/update/v0.12.1/to
   ```

2. Compare the local files with `from/` to see what this instance changed. Files unchanged
   locally can move to `to/` directly. Files changed only locally stay local. Files changed on
   both sides need a three-way manual merge: keep the local intent and apply the template intent.
3. Apply additions, modifications and deletions from `to/`; for a rename, move the local content
   to the new path instead of leaving both. Resolve conflicts by hand; do not use `git merge`,
   `git pull` or a remote.
4. Preserve instance-owned files and local records. Do not copy the template's `config.toml`
   over your own; merge new settings (for example a new tool's default setting) into it.
   Never copy `tmp/` from a snapshot.
5. Regenerate generated views with their owning commands. Do not copy generated files from `to/`.
6. Run the finish view before marking the update applied. `python tools/tools.py finish`
   starts with `check` at order 10 and any enabled optional closure checks; carry out its steps
   in ascending order and follow each owner README `## Finish`. `check` always runs; pytest is
   proportional to the change and the template's release CI already ran the full suite on the
   exact `to/` snapshot:

   ```text
   python tools/tools.py finish
   python -B -m pytest -q tests/integration/tools/<changed-tool>   # when tool code changed
   ```

   - docs, README, AGENTS, skills or handbook text only → `check` is enough;
   - clean template-owned merge with no local edits to tools/tests → do not run full pytest by
     default; run the owning tool tests when that tool's code or tests changed;
   - shared core/kernel/host/test-harness changes (`tools/kernel.py`, `tools/lib.py`,
     `tools/host/**`, `tests/support.py`, `tests/conftest.py`, `pytest.ini`), a merge conflict, or
     any local edit to template code/tests → run the full parallel suite:
     `python -B -m pytest -q -n 8`. CI runs the full suite for every release.
   When the scope is uncertain, run the full suite. Tests normalize a temporary copy and run
   in-process; see [tests/README.md](../../tests/README.md).
7. Only after the whole merge and the gates pass, copy the target release marker:

   ```text
   cp tmp/cache/update/v0.12.1/to/VERSION VERSION
   ```

   Use the actual target directory. The marker keeps its `v` prefix; after copying,
   `python tools/tools.py --version` and `spec.version` report that tag. Do not edit `VERSION`
   early: it is the record that the update was applied, and `update status` compares it with
   upstream.
8. Commit the merged result with the template version in the message:

   ```text
   sync: agent-workspace@v0.12.1 — <change>
   ```

   Do not add a remote or merge git histories. The template commit SHA is in `update.toml` if
   a reader needs the exact source.
9. After the commit and a final `check`, optionally clean the cache:
   `python tools/tools.py tmp cache clean update`. Then `python tools/tools.py update status`
   should report up to date for that release (unless a newer release exists).

## If the update cannot be completed

- Leave `VERSION` at the old version and keep the target cache for retry.
- Do not claim the update is applied, and do not commit a half-merged `VERSION` bump.
- Resolve conflicts or ask the owner; do not replace instance records with template files.
- A failed `update download` (after any silent retries or a deadline stop) leaves an existing
  target cache untouched. Re-run download or use `tmp cache clean update` to discard cached
  data.
- If `update notice` printed `update: check failed (...)` and `update status` also cannot reach
  the source, the check did not happen: leave the checkout unchanged and do not report it as up
  to date.

## Do not

- Do not add a git remote to the specialization.
- Do not merge the template and specialization histories.
- Do not overwrite `config.toml`, state entries, optional areas, sessions or records with
  template files.
- Do not execute downloaded template code during status/download.
- Do not edit `VERSION` before the merge passes its gates.
- Do not use an untagged template commit or a lightweight tag as a release.
