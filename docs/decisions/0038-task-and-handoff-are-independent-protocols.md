# 0038 — Task and handoff are independent protocols

- **Status:** Accepted
- **Date:** 2026-12-17
- **Supersedes:** 0037
- **Superseded by:** —

> View presentation amended by [ADR 0051](0051-generated-record-views-are-tables.md): state
> `current.md` and `history.md` render table rows (`| Status | ID | Title | Time |` and
> `| Status | ID | Title | Resolved |`) instead of compact index lines. The view item fields,
> ordering and protocol split below are unchanged; the current grammar is
> [view-format.md](../reference/view-format.md).

> Lifecycle amended by
> [ADR 0052](0052-handoffs-are-superseded-explicitly-and-reviewed-on-a-clock.md): a current
> handoff can also be closed by a `supersede` terminal event when a fresh handoff replaces it, and
> a current handoff outside `handoff_review_days` fails `state check`. The independent
> task/handoff protocols, receipts as evidence and explicit closure without automatic supersession
> remain; the replacement event and review clock address the accumulation revisit clause below.

## Context

The state area defines a task as one unit of work and a handoff as a message about one task. It
couples their lifecycles: `handoff new` requires a held, open task; `task claim` and `adopt` claim
every pending handoff of that task; `task cancel` dismisses them; a pending handoff is valid only
while its task is open; the current view shows only the newest pending handoff per task. A claim of
the task is also treated as receipt of its handoffs.

This creates a granularity failure. A task that has to carry a continuing line can never be
finished: every session adds another handoff, and a pending handoff blocks closure. The record
meant to be one deliverable becomes the only durable container for the whole line. This is
structural, not a discipline problem: writing any other handoff requires an open held task, so the
umbrella is the cheapest object to reuse. [ADR 0037](0037-forward-handoff-belongs-to-the-next-task.md)
tried to move the handoff to the next task and cap pending at one per task. It kept the coupling
and added two faults: the cap hid parallel continuations, and the next task could become the next
umbrella. It was withdrawn.

Research on work continuity points to different units:

- [A2A's task lifecycle](https://a2a-protocol.org/latest/topics/life-of-a-task/) groups related
  interactions under a `contextId` while every `Task` is a separate stateful unit. A terminal task
  is immutable; a refinement or parallel follow-up is a new task in the same context.
- [PowerContext RFC 0048](https://powercontext.oceanbase.io/en/rfcs/0048_handoff_artifact/) defines
  a handoff as a checkpoint and explicitly leaves tasks and parallel work outside its contract.
  [RFC 1223](https://powercontext.oceanbase.io/en/rfcs/1223_human_agent_work_continuity/) separates
  handoff, receipt and task outcome; a receipt does not grant authority. It keeps a workstream and
  an outcome record even without a task system.
- [Aries](https://github.com/ariesworx/aries/blob/v0.11.0/docs/concepts.md) tracks issues with
  claim leases, acceptance items and dependencies; a handoff is a note with state `done`,
  `partial` or `blocked` left on an issue for whoever continues. [gofer](https://github.com/inhere/gofer/blob/v0.204.0/docs/design/2026-10-05-work-items-and-steward-design.md)
  makes the work item the durable record across sessions and writes handoff reports into it.
- [Medplum's handoff guidance](https://www.medplum.com/docs/careplans/handoffs-and-escalation) makes
  the next obligation a new Task with its own owner and completion criteria; a parent link does not
  start it, and a reminder differs from a transfer of responsibility. [FHIR Task](https://hl7.org/fhir/R4/task.html)
  likewise tracks a task's own status, requester and owner.
- [Akka autonomous agents](https://doc.akka.io/sdk/autonomous-agents/coordination.html.md) treat a
  task as a typed, persistent unit of work. A handoff transfers ownership of that task; parallel
  work is delegation into separate tasks.
- [Temporal Continue-As-New](https://docs.temporal.io/workflow-execution/continue-as-new) keeps the
  same workflow ID while starting a fresh run from a checkpoint. A continuing line spans runs; it
  does not need one run to stay open forever.
- Clinical handovers are organised per patient and responsibility, not per task; one patient can
  carry several open actions. [Amazon Connect's case model](https://aws.amazon.com/cn/blogs/contact-center/rethinking-the-case-how-amazon-connects-approach-unlocks-the-future-of-customer-service/)
  separates the unit of work (contact or task) from the persistent case container.
- The [OpenAI Agents SDK handoff](https://openai.github.io/openai-agents-python/handoffs/) is control
  transfer inside a single run. It is not a durable cross-session checkpoint and is not this
  protocol's model.

The common split is: a task is a bounded commitment with an owner and an outcome; a handoff is a
checkpoint at a boundary; a receipt is evidence that someone read the handoff, not ownership of
work. Continuity can outlive every individual task, and the two records are different kinds of
message. Pure handoff notes alone would lose claims, checked completion and waiting; retaining task
as the commitment record and removing every structural relation gives each protocol one job.

## Decision

Task and handoff remain two state protocols with independent lifecycles. There is no structural
relation between them: no shared field, view join, event subscription or cross-check. A handoff may
mention task IDs in its authored prose, but that is text, not a reference.

### Task

A task remains one bounded deliverable: a Goal and a checkable Done when, with the existing three
orthogonal properties — progress, claim and waiting. `finish` records the checked outcome;
`cancel` records why it stopped. A task is not a line of work and does not own continuity.

| state \ event | finish | cancel | reopen |
|---|---|---|---|
| open (initial) | [holder, checked] finish() → done | [holder, reason] cancel() → void | ✗ |
| done (terminal) | ✗ | ✗ | [reason] reopen() → open |
| void (terminal) | ✗ | ✗ | [reason] reopen() → open |

The claim and waiting matrices are unchanged. What changes is every link to handoff:

- `task claim` and `adopt` change ownership only. They do not acknowledge, claim or retire any
  handoff.
- `task finish` and `task cancel` depend only on the task's own progress, holder and evidence. They
  never fail because a handoff is open, and they never retire one.
- `task yield`, `wait`, `wake`, `note` and `reopen` have no handoff effect either.
- A task record holds no handoff reference, and the task view shows none.

A task can finish while any number of handoffs, in any state, mention it in prose. Multiple tasks
may be open and claimed by different sessions; that is the unit of parallel execution.

### Handoff

A handoff is an independent continuation checkpoint at a session boundary: why the session stopped,
where the work stands, what to do first, what will bite, and what evidence supports it. Its five
authored sections are unchanged. It is a record, not a unit of work: no session holds it, it has no
task relation, and nothing waits on it.

```text
# matrix: handoff
initial: pending

| state \ event | acknowledge | retire |
|---|---|---|
| pending (initial) | [session ≠ written_by, new receipt] acknowledge() → acknowledged | [reason] retire() → retired |
| acknowledged | [new session ≠ written_by] acknowledge() — | [reason] retire() → retired |
| retired (terminal) | ✗ | ✗ |
```

- **`pending`** is current and has no receipt yet.
- **`acknowledged`** has at least one receipt and is still current. A first receipt moves the record
  from `pending` to `acknowledged`; later distinct receipts leave the state `acknowledged`.
- **`retired`** is terminal and no longer current. It does not mean the work ended; task outcomes
  live on tasks. Receipts recorded before retirement remain.
- **`acknowledge`** records a receipt for the calling session and a timestamp. The session must not
  be `written_by` and must not already have a receipt. A duplicate acknowledgement by an existing
  recipient is an idempotent success that appends nothing. A writer can never acknowledge its own
  handoff.
- **`retire`** takes a non-empty reason and may be called by any workspace session from `pending` or
  `acknowledged`, including the writer and a session that has acknowledged it. It records the
  actor, reason and time.
- Creation is not a matrix event: `handoff new` writes a `pending` record with no receipts.
- Acknowledging confers no task ownership, no claim and no authority. It is not required before
  claiming a task or retiring a handoff.

Invariants:

- `pending` has no receipts, no retirement event and no `resolved_at`.
- `acknowledged` has at least one receipt, no retirement event and no `resolved_at`.
- `retired` has exactly one retirement event and a `resolved_at`; receipts recorded before
  retirement remain part of the record.
- Receipt sessions are unique, are never `written_by`, resolve in the session registry, and precede
  retirement.
- Receipts and retirement are append-only events in the handoff's generated Events block, with
  session and timestamp. Event times are non-decreasing, a retirement's `resolved_at` equals its
  event time, and the lifecycle state and receipts must agree with that log. Records carry none
  of `task`, `tasks`, `claimed_by`, `dismissed_reason` or `legacy_*`.
- No handoff event changes a task, and no task event changes a handoff.

Because several sessions may acknowledge or retire one handoff, these transitions are
read-modify-write operations. State commands and the folds, reads and checks that inspect their
records run under the state-area host lock at `tmp/cache/state/state.lock`; an atomic file replace
alone would not prevent lost receipts or a read that straddles a write.

### Decoupling and granularity

- **Task** is the commitment record: who holds it, what Done means, what check passed, what was
  cancelled or reopened. **Handoff** is the checkpoint record: what is true now, what next, what
  bites, what evidence exists. Neither reads the other.
- A handoff needs no task. To keep a line alive, write the next handoff; to deliver, create, claim
  and finish a task. There is no umbrella task and no task is created just to hold a handoff.
- A handoff can cover zero, one or several tasks in its prose, and several handoffs can mention one
  task. It cannot be used to claim, finish, identify or enumerate tasks. If no task exists, the
  next work may be a discussion or decision; that is legitimate.
- Multiple `pending` or `acknowledged` handoffs coexist. There is no per-task cap, no auto
  supersession and no newest-only view. A writer or successor retires an obsolete handoff
  explicitly, with a reason that may name its replacement.
- Task claim remains the only ownership act. Receipt is not acceptance of work. A task claimed or
  finished has no effect on any handoff, and an acknowledged handoff can name a task that no one
  has claimed.
- No workstream protocol is added now. A workstream is a container for several lines; it is not
  needed for the two-record split and must not be simulated by an evergreen task.

### Interface

Commands:

- `handoff new --title <title>` creates a pending handoff. It accepts no task argument.
- `handoff acknowledge <handoff-id>` records one receipt.
- `handoff retire <handoff-id> --reason <text>` retires one current handoff.
- `handoff claim` and `handoff dismiss` are removed. Task commands are unchanged.

The handoff manifest and record carry `state`, `written_by` and `resolved_at`; the generated Events
block carries receipt and retirement events. `task`, `claimed_by` and `dismissed_reason` are not
new-record fields. The task and handoff protocols declare no publications or subscriptions; the
old `task.claimed` / `task.void` events and handoff's subscription are removed. Both protocols keep
their existing prefixes and area.

Views:

- Views are compact index lines: `- [status] ID — title · <RFC 3339 time>`; actor, receipts,
  retirement reason and other record detail stay in the record (ADR 0039).
- `current.md` lists every `pending` and `acknowledged` handoff, `pending` first and then ID
  ascending. There is no grouping by task and no newest-only selection.
- `history.md` lists every `retired` handoff by `resolved_at` ascending, then ID ascending.
- Task views never show handoffs. Handoff titles remain their own H1 without `Handoff — `;
  nothing in the view claims a task relation.
- Handoff counts: current is the number of pending plus acknowledged handoffs; history is the total
  number of retired handoffs.

Checks:

- Handoff validation covers the five authored sections, Events marker, H1, state/event/receipt
  agreement, unique non-writer receipts, retirement last and reasoned, session references and
  `resolved_at`.
- Task checks are unchanged apart from losing all handoff rules. The old rule that a pending
  handoff must point at an open task is gone.
- Views and folds derive only within each protocol.

### Normalization

Existing handoff records were normalized once; there is no compatibility layer and no
`legacy_*` field in the protocol:

- The old scalar `task` is dropped. Bodies and old task records are untouched; the old umbrella
  task was closed explicitly by its holder rather than by migration.
- Old `pending` remains `pending` with zero receipts.
- Old `claimed` and `dismissed` became `retired` with zero receipts. Each received one real
  retirement event at its old `resolved_at`, with the old claimant as actor and the reason
  `closed by the former task-bound claim`; no receipt was invented. The old resolution time is
  preserved.
- Each handoff has the generated Events block. Legacy fields are rejected by the check; there is
  no special view or validation branch for old shapes.

### Accepted boundary

This decision accepts the two independent protocols, the handoff lifecycle
`pending → acknowledged → retired` with append-only receipts, untouched task semantics and the
normalization above. Implementation follows as one reviewed change.

## Rationale

- **Separate the deliverable from continuity.** The old coupling made the task both the promise and
  the memory of the line, so finishing it would erase the only place continuation could live. Once
  a handoff needs no task and a task needs no handoff, the umbrella disappears without a new
  container.
- **Keep task for commitment.** A handoff is a message about the next step; it has no claim, no
  Done when and no checked outcome. Removing task would either lose those guarantees or make
  handoff absorb task's state and become a task by another name. Research systems keep a persistent
  work item with claims/acceptance and attach handoff notes (Aries, gofer) or keep a workstream and
  a distinct task outcome (PowerContext). Here the persistent work item is called `task`; the
  checkpoint is `handoff`.
- **Pending and acknowledged are different conditions.** `pending` says no successor has receipted
  it; `acknowledged` says at least one has, and the handoff is still current. Unlike a terminal
  claimed state, acknowledgement does not consume the handoff: several successors may need the
  same brief. `retired` is the only terminal state and says only that the record is no longer
  current.
- **A receipt is not ownership.** Acknowledgement describes a reader; it is neither ownership nor
  completion. Task claim remains the only way to hold work. A handoff never grants or records
  execution ownership, and a task claim never records a receipt.
- **No structural reference is the point.** Optional task references would preserve some
  convenience, but they keep a task-shaped hook in the handoff record, invite the umbrella pattern
  back, and need join/ref checks in both views. Referencing tasks in prose costs automatic linkage
  and buys independent protocols that can change separately.
- **Any session may retire; no automatic supersession.** The writer may be gone; a successor may
  need to clear a stale or replaced checkpoint. Retirement is attributed, reasoned and kept in
  history, so it edits currentness, not evidence. A per-task cap or auto-retire would delete real
  parallel continuations; only a human or session knows which branch is obsolete.
- **No workstream yet.** The research's scope/case container is real, but it exists to hold identity
  and authority across several lines. This workspace has one line and one state area; adding a
  third lifecycle now could become the next umbrella. The handoff chain and prose carry continuity;
  add a workstream only when multiple concurrent lines need stable grouping.
- **Why not 0037?** Forward handoff kept the task as the handoff's owner, capped pending at one per
  task and made task claim the receipt. It could not preserve parallel branches or zero-task
  continuations and still created an evergreen next task. This decision keeps its valid half — the
  outcome belongs to the task and the handoff points forward — and removes the ownership coupling.

## Consequences

- The task protocol loses every handoff subscription and side effect; handoff becomes the owner of
  its own state, receipts and retirement. No new tool, protocol or area is introduced.
- The handoff protocol is rewritten: `pending/acknowledged/retired` and `acknowledge/retire`
  replace the old `pending/claimed/dismissed` and `claim/dismiss`; the task relation and task
  subscription are removed; record fields, Events handling, view, checks and README change. Task's
  own state table is untouched except for one invariant sentence; succession is untouched.
- State protocol commands, folds, reads and checks now take the state write lock. Concurrent
  acknowledgement of one handoff keeps both receipts instead of racing the read-modify-write. The
  lock is transient under `tmp/cache/state/`; do not clean that cache during a state command, and
  a later command recreates the lock after `tmp cache clean state`.
- Existing handoffs are normalized as described: old `claimed`/`dismissed` records are retired
  history with zero receipts and a retirement event at their old resolution time; old pending
  remains pending with zero receipts; old tasks are not changed. No legacy field or compatibility
  branch survives. The old auto-claim, auto-dismiss and finish guard are never implemented.
- Documentation, STMs, the session-lifecycle skill and the end-to-end relay that described or
  exercised task-bound handoffs are updated. Accepted ADRs that record the old flow remain history;
  ADR 0037 is superseded by this one.
- Users see all current handoffs; retiring stale checkpoints is explicit. Acknowledging a handoff
  assigns no work: unclaimed or finished tasks remain whatever their own records say.
- No generated state record is rewritten by the design itself; the one-time migration is a separate
  reviewed data change.

## Revisit when

- Several concurrent lines of work need stable identity, grouping or access boundaries: add a
  workstream/case protocol and let handoffs and tasks optionally reference it; do not revive an
  evergreen task as the container.
- A receipt must transfer responsibility or grant authority, or a session must accept an obligation:
  design a separate acceptance/lease step rather than overloading `acknowledge` or task claim.
- A machine-readable handoff↔task link becomes essential for navigation or checks: consider a
  read-only relation outside both lifecycles rather than restoring a required task field.
- Current handoffs accumulate despite explicit retirement: choose a retention or replacement policy,
  not a hidden cap or automatic per-task supersession.
- The workspace becomes multi-user or concurrent writes grow beyond one state lock: strengthen
  serialization and access policy; receipts are evidence only, not permissions.
- Task remains unused after a fair decoupled trial: consider one work item with handoff notes (the
  Aries/gofer shape) rather than deleting the commitment layer from handoff notes.
