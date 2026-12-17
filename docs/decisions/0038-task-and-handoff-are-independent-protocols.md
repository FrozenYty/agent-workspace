# 0038 — Task and handoff are independent protocols

- **Status:** Proposed
- **Date:** 2026-12-17
- **Supersedes:** 0037
- **Superseded by:** —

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
umbrella.

Research on work continuity points to a different split:

- [A2A's task lifecycle](https://a2a-protocol.org/latest/topics/life-of-a-task/) groups related
  interactions under a `contextId` while every `Task` is a separate unit. A terminal task is
  immutable; a refinement or parallel follow-up is a new task in the same context.
- [PowerContext RFC 0048](https://powercontext.oceanbase.io/en/rfcs/0048_handoff_artifact/) defines
  a handoff as a checkpoint and explicitly leaves tasks and parallel work outside its contract.
  [RFC 1223](https://powercontext.oceanbase.io/en/rfcs/1223_human_agent_work_continuity/) separates
  the handoff, the receiver's receipt and the task outcome; a receipt does not grant authority.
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
checkpoint at a boundary; a receipt is evidence that someone read it, not ownership of the next
work. Continuity can outlive every individual task.

## Decision

Task and handoff remain two state protocols, but their lifecycles are independent. A task is a
finite deliverable. A handoff is a continuation checkpoint. The only relation is an optional,
read-only reference from a handoff to zero or more tasks. No event in one protocol changes a record
in the other. No workstream protocol is added now.

### Task

A task is one bounded deliverable: a Goal and a checkable Done when, with the existing three
orthogonal properties — progress, claim and waiting. `finish` records the checked outcome;
`cancel` records why it stopped. A task is not a line of work and does not own continuity.

| state \ event | finish | cancel | reopen |
|---|---|---|---|
| open (initial) | [holder, checked] finish() → done | [holder, reason] cancel() → void | ✗ |
| done (terminal) | ✗ | ✗ | [reason] reopen() → open |
| void (terminal) | ✗ | ✗ | [reason] reopen() → open |

The claim and waiting matrices remain unchanged. What changes is every link to handoff:

- `task claim` and `adopt` change ownership only. They do not acknowledge, claim or retire any
  handoff.
- `task finish` and `task cancel` depend only on the task's own progress, holder and evidence. They
  never fail because a handoff is open, and they never retire one.
- `task yield`, `wait`, `wake`, `note` and `reopen` have no handoff effect either.
- A task record holds no handoff reference.

A task can therefore finish while any number of handoffs, open or retired, reference it. A new task
can be opened while old handoffs still refer to its predecessor. Multiple tasks may be open and
claimed by different sessions; that is the unit of parallel execution.

### Handoff

A handoff is a continuation checkpoint at a session boundary: why the session stopped, where the
work stands, what to do first, what will bite, and what evidence supports it. Its five authored
sections are unchanged. It is a record, not a unit of work: no session holds it, and nothing waits
on it.

Its lifecycle has two states and two events:

```text
# matrix: handoff (proposed)
initial: open

| state \ event | acknowledge | retire |
|---|---|---|
| open (initial) | [session ≠ written_by, session not in receipts] add_receipt() — | [reason] retire() → retired |
| retired (terminal) | ✗ | ✗ |
```

- `open` means the handoff is still current. It may have zero or more receipts; the state does not
  change when it is acknowledged.
- `retired` means it is no longer current. It is terminal and never reopened. It does not mean the
  work ended; task outcomes live on tasks.
- Creation is not a matrix event: `handoff new` writes an `open` record with zero receipts and zero
  or more task references.
- `acknowledge` records a receipt for the calling session and a timestamp. The session must not be
  `written_by` and must not already have a receipt. Any number of distinct sessions may acknowledge
  one handoff; each appends one receipt. A duplicate acknowledgement by an existing recipient is an
  idempotent success: it adds nothing and changes no timestamp. A writer can never acknowledge its
  own handoff.
- `retire` takes a non-empty reason and may be called by any workspace session from `open`,
  including the writer and a session that has acknowledged it. It records the actor, reason and
  time, keeps all receipts, and enters `retired`.
- Acknowledging confers no task ownership, no claim and no authority. It is also not required
  before claiming a referenced task or before retiring the handoff. A session continuing the same
  work under the same session ID has no one else to acknowledge to; it claims the referenced tasks
  and retires the old checkpoint. Receipts exist for a different session that read the checkpoint.

The following invariants hold:

- `state = open` records have no retirement event and no `resolved_at`.
- `state = retired` records have exactly one retirement event with an actor, reason and time, and a
  `resolved_at`; receipts received before retirement remain part of the record. The only exception
  is a migrated legacy record carrying `legacy_state`, which never gains a fabricated retirement
  event.
- Receipt sessions are unique, are never `written_by`, resolve in the session registry, and have
  times not later than retirement time.
- An open handoff need not ever be acknowledged; an open handoff with no receipts is still current,
  not blocked.
- Attempting `acknowledge` or `retire` on a retired handoff fails.

Receipts and retirement are append-only events with session and timestamp, carried in the handoff's
generated Events block as task actions are. The lifecycle `state` and `resolved_at` must agree with
that log; there is no second mutable receipt counter. The handoff protocol owns this history; no
separate receipt protocol exists.

Because several sessions may acknowledge or retire one handoff, these transitions are
read-modify-write operations. They must run under a state-area host lock (or an equivalent
compare-and-swap) so that two simultaneous acknowledgements, or an acknowledgement racing a
retirement, cannot lose a receipt. An atomic file replace alone is not sufficient.

### Relation

A handoff may reference zero or more tasks; a task may be referenced by any number of handoffs.
The relation is owned by the handoff: its `tasks` list is fixed when the handoff is created, and
there is no reverse handoff field on a task. To reference tasks created later, write a new handoff.
The reverse view is derived by folding.

- References may name tasks in any state: open next work, an unclaimed or held task, a finished
  outcome, or a cancelled task used as context. Every referenced ID must resolve; a reference list
  contains no duplicates.
- There is no cap per task, per session or per handoff. Several open handoffs may refer to the same
  task; one handoff may refer to several tasks; zero references are allowed.
- There is no validity coupling between the two lifecycles. Every combination of handoff state and
  referenced task state is legal; the old rule that an open handoff must point at an open task is
  removed.
- Creating, acknowledging or retiring a handoff never changes any task. Any task transition never
  changes any handoff.

| event | Task effect | Handoff effect |
|---|---|---|
| task claim / adopt | owner changes | — |
| task yield / wait / wake | task property only | — |
| task finish / cancel | terminal state + outcome | — |
| task reopen | returns to open | — |
| handoff new | — | adds an open checkpoint with 0..n task refs |
| handoff acknowledge | — | appends a receipt; state unchanged |
| handoff retire | — | open → retired |

The dash means no effect. These are two independent state machines joined by an optional
many-to-many reference, not one composed lifecycle.

### Granularity and workflow

- **A task is one deliverable that can be finished on its own.** Its Done when must be checkable
  without promising that a successor will continue the line. If a goal can only be left by writing
  a handoff, it is not a task. An ongoing objective is carried by successive handoffs, not by an
  evergreen task.
- **A handoff is a checkpoint at a stop, not a report per task.** It can cover one deliverable,
  several parallel deliverables, or an open question before any deliverable exists. The outcome of
  a deliverable belongs in `task finish`; the handoff states what is true now and what comes next.
- **No umbrella task is needed.** `handoff new` requires no task, held or otherwise. To keep a line
  alive, write the next handoff. Create tasks only for concrete deliverables and reference them
  when they already exist; if the next work is a discussion or decision, a zero-reference handoff
  is legitimate. Do not invent a "continue" task just to hold a handoff.
- **Parallelism uses tasks and receipts.** Different sessions claim different open tasks; a single
  handoff can reference several of those tasks and several sessions can acknowledge it. Several
  open handoffs can also refer to one task as alternative continuations. Only one session can hold
  a given task. Receipt and ownership are separate: views show both who acknowledged a handoff and
  which referenced tasks are still unclaimed, so an unowned next step is visible rather than
  implied by a receipt.
- **No automatic supersession.** All open handoffs stay current until explicitly retired. Writing
  a new handoff does not retire older ones: parallel continuations must not disappear. A writer or
  successor retires an obsolete handoff with a reason, which may name the newer checkpoint that
  replaces it. No cap, hidden newest-only view or task-keyed auto-dismiss exists.
- **No workstream protocol now.** A stable scope or case is useful where several independent lines
  need their own identity, grouping or access boundary. This workspace has one state area and one
  line of continuity per handoff chain; adding a workstream now would create a third lifecycle that
  could become the next umbrella. Add one only when multiple concurrent lines need stable grouping;
  never use an evergreen task as the workstream.

### Interface

Commands:

- `handoff new --title <title> [--task <task-id>]...` creates an open handoff with zero or more
  task references. There is no held/open task precondition. It prints the new `HND…` ID.
- `handoff acknowledge <handoff-id>` records one receipt.
- `handoff retire <handoff-id> --reason <text>` retires one open handoff.
- `handoff claim` and `handoff dismiss` are removed; the old `dismiss` semantics are replaced by
  `retire`. Task commands are unchanged.

The handoff manifest and record carry `state`, `written_by`, `tasks` (0..n), and `resolved_at`; the
Events block carries receipts and retirement. `claimed_by` and `dismissed_reason` are removed from
new records. The current handoff protocol subscribes to `task.claimed` and `task.void`; those
subscriptions and the task-side auto-actions are removed. Task events remain task facts with no
handoff subscriber.

Views:

- `current.md` lists every `open` handoff, with its receipts, its task references and each
  referenced task's progress and holder, plus `written_by` and time. It no longer shows only the
  newest pending handoff per task.
- `history.md` lists every `retired` handoff with its retirement actor, reason and time, and keeps
  its references and receipts.
- Task lines in current and history name the open handoffs that reference them, including terminal
  tasks; a handoff is counted once regardless of how many tasks it references. Handoff titles
  remain their own H1; the relation is shown in detail, not stolen into the title.
- Handoff counts: current is the number of open handoffs; history is the total number of retired
  handoffs.

Checks:

- The handoff protocol validates its state, receipt log and retirement fields against the matrix:
  unique recipient sessions, no writer receipts, state agreement, terminal immutability and
  resolved time.
- Every task reference resolves and the list has no duplicates; a reference is legal in every task
  state.
- The old rules that an open handoff must point at an open task, that a task claim acknowledges
  handoffs, and that a task cancel retires them are removed from handlers, checks and views.
- Task checks and claims remain unchanged otherwise.

### Migration

This is a one-time migration after approval, not a rewrite of the reasons or evidence in old
records. It never turns an old auto-claim into a receipt.

- The old scalar `task` becomes a one-element `tasks` list. The handoff's prose stays as written.
- An old `pending` handoff becomes `open` with zero receipts. Its writer and references remain.
- An old `claimed` or `dismissed` handoff is normalised to `state: retired` with zero receipts. It
  is not a retirement by some known actor, so it must not receive an invented `retired_by` or
  acknowledgment event. Migration records `legacy_state: claimed` (or `dismissed`) and, where
  present, the old actor/resolution data as legacy metadata; checks accept such terminal records
  without a modern retirement event. New commands never write this marker.
- Tasks are not rewritten or auto-closed. After migration, the old umbrella and its history remain
  visible; the owner closes the umbrella explicitly and writes a new checkpoint that names the
  actual next tasks, or no tasks if the next step is a decision. The old pending handoff can then
  be retired with a reason.
- Migration is a one-time reviewed change. It is not part of approving this ADR and no record is
  changed by this draft.

### Approval

Approval accepts this shape, not its implementation:

- task and handoff are independent protocols; no workstream is added;
- a handoff is `open` or `retired`, with append-only receipts that do not change state, and any
  session may explicitly retire it;
- a handoff references zero or more tasks in any state, with no cap and no automatic supersession;
- legacy `claimed`/`dismissed` records become terminal history with zero receipts, never new
  receipts.

Implementation (handlers, record format, views, checks, migration, tests and documentation) follows
as a separate change.

## Rationale

- **Separate the deliverable from continuity.** The old coupling made the task both the promise and
  the memory of the line, so finishing it would erase the only place continuation could live. Once
  a handoff needs no task and a task needs no handoff, the umbrella disappears without a new
  container.
- **A receipt is not a lifecycle stage.** Acknowledgement describes a reader; it is neither
  ownership nor completion. Making it a state would hide a still-current brief as soon as one
  session read it, which is wrong when several successors need it. Receipts as append-only
  attributes keep the handoff open until somebody says it is no longer current.
- **Many open handoffs are normal.** A single task can have alternative next directions, a line can
  fork to several successors, and one checkpoint can name several tasks. A per-task pending cap
  answers a display problem by deleting real parallel continuations. Showing all open handoffs and
  retiring stale ones explicitly is honest; no automatic supersession is safe because only a human
  or session knows which branch is obsolete.
- **Any session may retire.** The writer may be gone; a successor may need to clear a stale or
  replaced checkpoint. Retirement is attributed, reasoned and kept in history, so it edits
  currentness, not evidence. Restricting it to the writer would recreate orphaned handoffs;
  restricting it to acknowledgers would make a never-acknowledged stale brief permanent.
- **Task claims remain the only ownership.** A receipt must not pretend to accept work. A session
  that wants the work claims the relevant task; the view shows both sides (receipts and task
  holders), including tasks left unclaimed. This follows the distinction between receipt and
  authority in PowerContext and between a reminder and a transfer in Medplum.
- **No workstream yet.** The research's scope/case container is real, but it exists to hold identity
  and authority across several lines. This workspace has one line; a new protocol risks becoming a
  new umbrella. The handoff chain and its task references already carry continuity. If scope or
  concurrent lines appear, add a workstream as a distinct container; do not overload a task.
- **Why not 0037?** Forward handoff kept the task as the handoff's owner. Its one-pending rule
  could not preserve parallel branches, and its next-task ritual still created an evergreen task
  when no task existed yet. This decision keeps its valid half — the outcome belongs to the task
  and the handoff points forward — and removes the ownership coupling.

## Consequences

- The task protocol loses every handoff subscription and side effect; handoff becomes the owner of
  its own state, receipts, retirement and optional task references. No new tool, protocol or
  area is introduced.
- The handoff record needs a multi-reference field and an append-only receipt/retirement log. The
  current scalar frontmatter and the task-only Events handling must be extended; the protocol
  manifest, handler, views and checks change accordingly. Several-session transitions require a
  state-area serialization rule.
- Existing handoffs are migrated as described: terminal legacy `claimed` records are not receipts
  and are not current. The old pending record remains open until retired; old tasks are untouched.
  The old auto-claim and auto-dismiss are removed; no finish guard is introduced.
- Documentation, STMs, skills and the end-to-end relay that currently describe or exercise
  task-bound handoffs must be updated after acceptance. ADR 0037 remains history as superseded.
- Users see more open handoffs than before because no newest-only hiding remains. The cost is
  deliberate: retiring stale checkpoints is an explicit act, and every branch stays visible.
- Acknowledging a handoff does not assign anyone work. An acknowledged handoff whose referenced
  tasks stay unclaimed is visibly unowned; a zero-reference handoff may remain open until retired.
  That is the intended boundary between context and commitment.
- No code, state record or generated view is changed by this ADR.

## Revisit when

- Several concurrent lines of work need stable identity, grouping or access boundaries: add a
  workstream/case protocol and let handoffs and tasks optionally reference it; do not revive an
  evergreen task as the container.
- A receipt must transfer responsibility or grant authority, or a session must accept an obligation:
  design a separate acceptance/lease step rather than overloading `acknowledge` or task claim.
- Open handoffs accumulate despite explicit retirement: choose a retention or replacement policy,
  not a hidden cap or automatic per-task supersession.
- Handoff lineage becomes important (which checkpoint replaced which): add an optional predecessor
  link or an explicit `--retires` transaction, without inferring it from task identity.
- The workspace becomes multi-user or concurrent writes are common: strengthen state write
  serialization and access policy; receipts are currently evidence only, not permissions.
- Tasks need decomposition into subtasks or parent containers: design that explicitly rather than
  making a parent task the handoff owner.
