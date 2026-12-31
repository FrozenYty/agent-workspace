# 0039 — State views are compact attention-ordered indexes

- **Status:** Accepted
- **Date:** 2026-12-17
- **Supersedes:** —
- **Superseded by:** —

> Amended by [ADR 0051](0051-generated-record-views-are-tables.md): state `current.md` and
> `history.md` presentation is now a table per section (`| Status | ID | Title | Time |` and
> `| Status | ID | Title | Resolved |`); item fields, attention ordering, section order and
> Counts semantics are unchanged. The line shape in the Decision below describes v0.8.0 history;
> the current grammar is [view-format.md](../reference/view-format.md).

> Amended by [ADR 0053](0053-roles-hold-tenure-events.md): state protocols are task and handoff
> only; identity's tenure order is TEN ID ascending and its views are role/offer and tenure
> tables. The attention-order rule for state views remains.
>
> Ordering amended by [ADR 0054](0054-tenure-is-one-role-log.md): identity's active roles and
> open offers sort by PER ID, and its global history projection sorts by event `at`, then TEN ID,
> then event line order. Within a TEN record, line order is authoritative.

## Context

`state/current.md` and `state/history.md` had grown into summaries: every line carried owner,
receipts, retirement actor and reason, identity, and a timestamp. The handoff protocol also kept a
parallel `legacy_*` schema for migrated records, with its own view and validation branch. The view
was duplicating the record and its length was set by free text.

Ordering had also drifted. ADR 0007 and ADR 0029 leave order with the view, and each protocol could
choose what its items mean. Task `current` still followed the old `claimed → waiting → open`
preference; handoff and succession used ID order; history used ID creation order even though it
displays `resolved_at`. Section order was a manually numbered manifest field, while Counts
followed protocol load order, so the two orders could disagree. Views must use the one timestamp
format in [time.md](../reference/time.md) and ADR 0021.

## Decision

- **A state view line is an index, not a summary.** Every current and history item has exactly:

  ```text
  - [status] ID — title · <RFC 3339 view time>
  ```

  The view item carries `section`, `order`, `status`, `id`, `title` and `time`; `detail` is
  removed. `time` is rendered by `lib.view_stamp` or `lib.view_id_stamp` and keeps the full
  RFC 3339 form: seconds and offset. A history line uses `resolved_at`; a current line uses the
  protocol's documented display time (ID time for open tasks and current handoffs/successions;
  latest relevant event time for claimed/waiting tasks).

- **Order remains view-owned, under one shared attention philosophy.** Protocols still return
  their own `order`; the engine does not impose a global sequence (ADR 0029). For `current`, the
  protocol maps each status to an attention class and lists the classes in this order:

  1. **Needs a first hand** — no one has taken the next action: `open` task, `pending` handoff,
     `offered` succession.
  2. **Blocked** — someone holds it but progress is blocked: `waiting` task.
  3. **In hand or received** — normal progress or already received: `claimed` task,
     `acknowledged` handoff.

  Within a class, the protocol's natural key breaks ties: state records use ID ascending;
  identity-scoped records use identity, then ID. `history` is the audit timeline: `resolved_at`
  ascending, then ID ascending. The derived orders are:

  | Protocol | `current` | `history` |
  |---|---|---|
  | task | `open → waiting → claimed`, then ID | `resolved_at`, then ID |
  | handoff | `pending → acknowledged`, then ID | `resolved_at`, then ID |
  | succession | identity, then ID | `resolved_at`, then ID |

  This explicitly replaces the old task `current` order in ADR 0007 and the ID-creation history
  order. A new protocol must map its current states to the attention classes; it may not invent
  an arbitrary order. [`state-protocol.md`](../reference/state-protocol.md#view-owned-order) owns
  the full rule.

- **Sections and Counts share a derived order.** State view sections are alphabetical by title
  (`Handoffs → Successions → Tasks`); Counts follows the same order. Numeric `order` is removed
  from `[[sections]]` manifests, following ADR 0031's preference for order derived from names
  rather than hand-picked positions. Section order is shared view structure; item order stays
  with the protocol.

- **No legacy protocol state or fields survive.** `legacy_state`, `legacy_task` and
  `legacy_claimed_by` are removed from records, checks, views, READMEs and ADR 0038. Old closed
  handoffs were normalized into ordinary `retired` records with one real retirement event at
  their old resolution time and zero receipts. The check rejects `legacy_*`; there is no
  compatibility branch.

## Rationale

- A view answers "what is here and where do I look next?"; the record answers "what happened and
  why?" Copying record detail into the index lengthens it without adding authority.
- Attention is the scarce resource a current view allocates. Unhandled work comes before blocked
  work, and blocked work before work already moving. The classes are universal, while each
  protocol supplies its own state meanings, so the result is derived rather than one-size-fits-all.
- History is read as an audit trail; ordering by the resolution time it displays is both
  chronological and consistent with the visible line. A protocol's natural key keeps equal
  attention classes deterministic.
- Alphabetical section order lets a new protocol arrive without choosing a slot; Counts cannot
  disagree with the body when both come from the same list. ADR 0031 rejected manual order for
  tools for the same reason.
- A single timestamp format already existed; view width is not a reason to invent another one.
- A migration that remains in the schema becomes a permanent second protocol. Normalizing the
  records once removes that branch and makes all state records obey the same invariants.

## Consequences

- `state.py` formats one fixed line, orders sections by title and emits Counts in section order;
  it still sorts items only by the protocol's returned `order`. Protocol `view()` functions
  return `time` instead of `detail` and implement the orders above.
- Task, handoff and succession READMEs and the state-protocol reference state the ordering and
  time source; tests lock line shape, ordering, section order, Counts order and legacy rejection.
- Protocol manifests drop numeric section order; `PROTO-3` and `protocol.md` no longer require
  it. Other tools' hand-written views are unaffected.
- Existing handoff records are normalized with retirement events; old task references and all
  `legacy_*` fields are gone. No state machine, command name or event name changes.
- View lines contain less information by design; actor, receipts, reason and other detail require
  opening the record.

## Revisit when

- a protocol gains explicit priority, severity or due-time fields, so attention is no longer
  determined by status alone;
- a view becomes reader-specific (for example, "my claimed work" first), which needs an owner or
  reader dimension;
- a protocol needs a non-alphabetical section order as a semantic requirement;
- timestamp display becomes short-form by a new time decision, or the workspace gains more than
  one timezone.
