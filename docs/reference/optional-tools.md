# Optional tools

This page owns the policy and contract for optional workspace tools. The guided procedure
lives in [start.md](../how-to/start.md); the manual procedure lives in
[specialize.md](../how-to/specialize.md); each optional tool's owner README owns its own
effects and steps in `## Enablement`.

## Meaning

A tool is optional when its `tool.toml` declares `optional = true`. Optional tools ship
disabled, and **whether to enable one is entirely the owner's choice**. There is no use-case
criterion, ranking, or assistant-side judgment that turns a tool on.

- A tool without `optional = true` is required: the kernel always discovers it, it has no
  `[tools.<name>].enabled` switch, and its owner README has no `## Enablement` section. Required
  does not imply content: handbook is required while its pages are owner-authored and an empty
  or absent handbook is valid; identity and memory remain the optional tools. See
  [ADR 0043](../decisions/0043-handbook-is-required-and-its-routes-are-read-before-work.md).
- `optional` controls enablement, not ordering. Canonical order is derived from manifests; see
  [architecture.md](architecture.md). Start and finish order is separate explicit metadata; an
  optional tool's phase rows appear only when the tool is enabled.
- A tool that was never enabled contributes no commands, no area and no checks; a disabled tool
  contributes no commands and no checks while its authored data remains on disk. Nothing
  substitutes for it or copies its data elsewhere.
- Enablement is not use. A skill's "when to use" guidance applies only after the owner has
  enabled the tool; a skill may check `spec`, but never enables a tool, and task context never
  authorizes enablement.
- Enabling a tool may run commands that create empty generated areas or views. Those are not
  authored records: setup creates no task, handoff, role charter, tenure record, tenure event,
  page, memory entry, use, recall, or other user record.

## Lifecycle phases

The [Start and finish lifecycle](lifecycle.md) owns phase admission, the complete phase tables and
the read-only rules. For optional tools:

- An optional tool may declare read-only startup and finish steps. Enablement `Effects` must say
  which rows it adds; the owner `## Start` and `## Finish` sections own their procedures.
- When memory is enabled, the workspace `startup` view adds `memory list` at order 25 and the
  `finish` view adds `memory check` at order 20. When identity is enabled, `startup` adds
  `identity brief` at order 15 and no finish row; aggregate `check` at finish 10 runs
  `identity check`. Enabling both adds `identity brief` and `memory list` to startup and
  `memory check` to finish; the default template has neither. Disabling a tool removes its rows
  from the views.
- Enablement is not use. The optional startup steps are read-only (`mutates = false`); all finish
  steps are read-only (`mutates = false`). Startup never searches, uses, writes, cites, assumes,
  offers, accepts, withdraws, releases or recovers. `memory search`, `use`, `verify`, `revise`,
  `retire`, `revive`, `index` and `identity new`, `assume`, `offer`, `accept`, `withdraw`,
  `release`, `recover`, `fold` are task or administrative actions and never phase steps; writing
  a memory or changing a role card or recording a tenure event is conditional task work, not phase
  work. Finish is strictly read-only; optional startup must not mutate.
- There is no footer, no config phase toggle, no `spec` phase array and no phase STM. Optional
  phase rows follow ordinary enablement/discovery; a disabled optional tool contributes none.

## Offer and consent

The assistant offers every optional tool once per setup, in canonical order, one at a time. It
applies the owner's choices only after the pass ends. Setup is optional and skippable, and no
persistent setup ledger is written.

Before the first offer, the assistant shows the itemized list of all optional tools (from the
`## Tools` map), each with a neutral one-line summary of what enabling it changes, and says that
all are off by default and the owner chooses. It never recommends, ranks, pre-selects, or infers
consent from the task, role, silence, an ignored prompt, or an earlier setup.

Each optional tool needs its own explicit yes. "Enable all" is accepted only after the itemized
list has been shown: read back the full list and its material effects, and confirm once if it
reverses an earlier explicit no.

| Owner reply | Handling |
|---|---|
| **yes** | Record yes for this tool; continue to the next; do not apply yet. |
| **no** | Record off; continue; do not ask "are you sure?". |
| **later** | Record off for this setup; continue; do not re-ask during this setup. The owner can ask to enable it later. |
| **default** | Leave every undecided tool off and stop asking; keep any earlier explicit yes. Apply only the explicit yeses. |
| **all off** | Cancel all optional choices, including earlier yeses; stop; apply no optional tool. |
| **enable all** | Only after the itemized list has been shown. Read back every tool and its material effects; if it reverses an earlier explicit no, confirm once. Apply all; stop. |
| **you decide** | Do not choose for the owner; leave the current and undecided tools off and stop asking; keep any earlier explicit yes. The owner can ask to enable later. |
| **what do you recommend?** | Explain effects and tradeoffs only; make no recommendation and no choice, and treat the question as no consent. The current tool stays off. |
| **explain** | Give more detail and the owner README link; ask the current tool again. |
| **finish / no more questions** | Apply the earlier explicit yeses; leave undecided tools off; stop. |
| **stop / cancel setup** | Apply nothing; stop. |
| silence or no answer | Not consent; do not enable; wait or stop. |

This table governs optional tools only; the required host facts are still configured as needed
to make the workspace usable. `stop / cancel setup` cancels the whole setup and applies nothing;
`finish / no more questions` applies the earlier explicit yeses and the required host facts.

Setup does not re-offer a tool the owner declined, and the workspace does not present setup
automatically in later sessions. The owner can ask to enable a tool at any time; a request to
reconfigure changes only what the owner asks for and preserves existing choices and data.
Setup is workspace-local: do not install Python, packages, launchers or DSH, add a git remote,
write secrets, or commit/push without the owner's request.

## Setup state

There is no setup ledger. A checkout is **unspecialized** only while it still matches the template
defaults: `[host].name = "generic"`, `[host].session_env = "WORKSPACE_SESSION_ID"`,
`[repo].command = "workspace"`, `[ids].prefix_length = 3`, no optional tool is enabled in
`config.toml`, no optional area exists, and no owner-authored handbook area exists (the template
ships none). Any other state is **specialized**; in particular, a checkout whose only local
content is `.agents/handbook/` is not an unspecialized template.

- Unspecialized + an owner request to configure: run the setup pass in
  [start.md](../how-to/start.md).
- Specialized + an owner request to configure or reconfigure: change only what the owner asks
  for (ask if the request names no change); skip the full offer pass and do not re-offer declined
  tools. The owner can ask to enable a specific tool later.
- Setup is never presented automatically in later sessions.

If the owner kept every template default, the checkout is indistinguishable from a fresh
template; an explicit request to run setup again may offer the optional tools again. This is a
known consequence of having no setup ledger, not silent re-offering.

## Discovery and switch

- The `## Tools` tables in [README](../../README.md), [architecture.md](architecture.md), and
  [roles.md](roles.md) list every tool in canonical order, enabled or not. `spec` and `--help`
  list only enabled tools; `startup` lists enabled tool startup steps plus the kernel `spec`
  row, and `finish` lists enabled tool finish steps (there are no kernel finish steps today).
  Do not use them to enumerate optional tools.
- Each optional tool's owner `README.md` has one `## Enablement` section. The guided setup reads
  that section for Effects, Enable, Verify, and Disable and roll back.
- The switch is `[tools.<name>].enabled` in `config.toml`; `[tools]` tables keep canonical order
  (`ARCH-3`). `optional` and the maps are checked (`ARCH-1`, `ARCH-2`, `ARCH-4`).
- Enabling or disabling is not just a flag edit: follow the owner README's `## Enablement` steps
  for folds, indexes, and checks. Areas are created by the owning commands, not by editing
  `config.toml`.
- Session-bound commands need the host's session binding (`[host].session_env`). `host check`
  prints a `session.id` row; resolve a warning or report the limitation honestly. Never verify the
  binding by creating a synthetic state record.
- A desired setup is not complete until the owner README's `Verify` commands and aggregate
  `check` pass; a command exiting 0 alone is not proof.

## Enablement contract

An optional tool's owner README has one `## Enablement` section, outside fenced code blocks,
with these H3 subsections in order:

| Order | Heading | What belongs there | What must not appear |
|---|---|---|---|
| 1 | `### Effects` | Concrete change before/after: paths/area, commands, generated views, phase rows added or removed by enablement (read-only startup/finish steps, with orders), cross-tool registrations (such as a state protocol), initial empty state, persistent data, check coverage, factual limits, and what disabling leaves behind. | Benefits, recommendations, "when to enable", or the global default-off/owner-choice policy. |
| 2 | `### Enable` | Exact `[tools.<name>]` table with `enabled = true` and ordered steps: config edit, required folds/indexes, checks. Do not create user records. | Criteria, advice, alternatives, or a full command catalogue. |
| 3 | `### Verify` | Copy-paste commands and the observable result that proves the state (for example `spec`, generated views including any enabled `startup`/`finish` rows, check exit codes) plus a failure signal. | "Run the checks" without an observable result, or proof based only on command success. |
| 4 | `### Disable and roll back` | Exact `enabled = false` steps, post-disable folds and checks, what disappears, what remains or is ignored, disable versus deliberate data deletion, and partial or irreversible effects. | "Disabling deletes data", automatic cleanup, or a generic rollback promise. |
| 5 | `### When disabled` (optional, last) | Only tool-specific off consequences not already covered above, such as another tool losing a registered protocol. | Global absent/off policy or a repeat of Effects. |

Each optional tool's `## Enablement` links to this page. The policy above is written once, here;
tool READMEs contain only tool-local facts and steps. Step-by-step prose is reviewed; `ARCH-4`
checks the machine-checkable contract:

- the tool is an optional top-level `tools/<name>/` tool;
- exactly one `## Enablement` H2, outside code fences;
- exactly the required H3s in order, with the optional `When disabled` last; H4 details are
  allowed, other H3s are not;
- every subsection has non-empty content;
- `Enable` contains a `[tools.<name>]` block with `enabled = true`; `Disable and roll back`
  contains a `[tools.<name>]` block with `enabled = false`;
- `## Enablement` contains a Markdown link (outside code fences) to
  `../../docs/reference/optional-tools.md`;
- non-optional tools must not declare `## Enablement`.

`ARCH-4` does not regex prose. A sentence that recommends enabling is a review failure, not a
check the tool can prove.

## Disabling and data

Disabling is not deletion. Disabling removes the tool's commands and protocol registration; an
authored area and its records remain on disk, and data deletion is a separate owner decision.
Any read-only startup/finish rows the tool declared disappear from both generated views when it
is disabled. Do not auto-clean or remove areas as a side effect of changing `enabled`.

A tool can register protocols or records in another tool. If those records remain, disabling the
tool can leave them unparseable; no current optional tool registers records in another tool.
When such a registration exists, follow the tool's `Disable and roll back` section: keep it
enabled, or make a deliberate data/protocol decision with the owner. There is no generic "roll
back to the template" path once records exist, and setup does not promise one.

## Adding or changing an optional tool

1. Add `tools/<name>/tool.toml` with `optional = true`, the entry module, and `README.md`.
2. Add `## Enablement` with the H3 contract above, linking this page. Put tool-specific facts in
   the owner README, not in the onboarding narrative. If it declares phase steps, follow the
   lifecycle admission rules, add the owner `## Start`/`## Finish` sections, and name the
   read-only rows in Effects and Verify; optional startup and all finish steps must be read-only.
3. Add one row to each `## Tools` map in README, architecture, and roles (`ARCH-1` enforces
   membership, order, and required/optional claims).
4. If the tool has settings or ID prefixes, add them to `config.toml` in canonical order
   (`ARCH-3`). If it owns an area, add a row to the `AGENTS.md` area table (manual today; no
   `area` manifest field exists).
5. Add behavior tests when a branch can fail, including enabled and disabled `startup`/`finish`
   rows if it declares phase steps; run `check` and pytest.

The guided setup and the manual procedure do not name current optional tools or their steps; the
maps and owner READMEs do. Adding an optional tool adds its map rows and owner README, not a
rewrite of the setup narrative. Required and
foundation tools add map rows but no `## Enablement`; a new foundation tool also declares
`base_order` (see [ADR 0031](../decisions/0031-tool-order-derives-from-base-order-and-names.md)).

## Checks and policy

- `ARCH-1` checks the documented tool maps: membership, canonical order, and required/optional
  claims.
- `ARCH-2` checks that every tool has an owner `README.md`.
- `ARCH-3` checks `config.toml` tool and prefix-group names and order.
- `ARCH-4` checks the optional `## Enablement` contract above.
- `STARTUP-1` and `FINISH-1` check phase declarations, including that optional-tool startup
  commands and every finish command are read-only; `STARTUP-2`/`FINISH-2` check the owner
  `## Start`/`## Finish` sections; `ROUTE-4`/`ROUTE-5` check the AGENTS boot. The
  [Start and finish lifecycle](lifecycle.md) owns admission and the current tables.
- [ADR 0032](../decisions/0032-onboarding-is-generic-and-optional-is-owner-choice.md) records
  the onboarding policy: the owner chooses, tools own enablement, and maps/manuals/orchestration
  stay separate.

No setup skill, translated README, generated tool map, or `area` manifest field is part of this
policy. Those remain deliberate future choices if the evidence changes.
