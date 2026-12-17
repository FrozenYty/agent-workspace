# 0037 — Forward handoff belongs to the next task

- **Status:** Superseded
- **Date:** 2026-12-17
- **Supersedes:** —
- **Superseded by:** 0038

## Context

This draft was withdrawn before acceptance; [0038](0038-task-and-handoff-are-independent-protocols.md)
replaces it. It is kept for the record and is not implemented.

The current state protocols define a task as one unit of work and a handoff as a message about one
task. `handoff new` requires a task that the writer holds and that is open; a pending handoff is
invalid once its task is terminal; `task claim` and `adopt` automatically claim pending handoffs.
That binds three different concerns to one lifecycle: the outcome of work already done, the
transfer of remaining work, and ownership of the task that will continue.

The observed failure mode follows from that binding. A task cannot be finished while it carries
a pending handoff, and a handoff cannot move to a task that is already done. A long-running task
therefore stays open forever while every session writes another handoff to it: a single open task
can accumulate dozens of handoffs and no completed tasks. The umbrella is not a discipline
problem alone; the protocol rewards it. Two smaller defects compound it: direct `handoff claim`
can acknowledge a handoff without claiming a task, and several pending handoffs on one task are
hidden behind the newest one while `task claim` claims all of them.

Research on work continuity supports a different split:

- [PowerContext RFC 1223](https://powercontext.oceanbase.io/en/rfcs/1223_human_agent_work_continuity/)
  separates the stable workstream, the transfer note (handoff), receiver acknowledgement (receipt)
  and the result of one attempt (task outcome); it does not create a second task system.
- [PowerContext RFC 1783](https://powercontext.oceanbase.io/en/rfcs/1783-handoff-session-rollover/)
  describes a session rollover handoff by objective, state, disposition, next action, evidence and
  omissions; it is an action entry, not a transcript summary.
- [Microsoft Agent Framework partial handoff](https://learn.microsoft.com/zh-tw/training/modules/aaai-apply-task-decomposition-multi-agent-azure/5-ensure-handoff-reliability-context-preservation)
  separates completed work from the remaining task, so the receiver knows what is settled and
  what it now owns.
- [7x24 agent shift handoff](https://dev.to/agenticos/7x24-operations-what-a-good-agent-shift-handoff-actually-looks-like-2ab5)
  makes unclosed events (not a time slice) the unit of handoff, keeps structured fields, and asks
  the receiver to confirm; the event record stays the mainline.
- [gofer work items](https://github.com/inhere/gofer/blob/v0.202.2/docs/design/2026-10-05-work-items-and-steward-design.md)
  separates a work item from a session: one work item spans sessions while sessions stop.
- [Coding agent handoff](https://dev.to/jackmueller/your-coding-agent-doesnt-need-more-context-it-needs-a-handoff-2m2j)
  treats handoff as a prepared object with evidence and explicit receipt/confirmation, not as a
  longer context dump.

The common rule is: the handoff is for the work still ahead, the outcome is for the work already
done, and ownership is needed for the work that continues.

## Decision

Proposed: make the handoff **forward-looking**.

- A **task** remains one deliverable with a checkable Done when, progress (`open`/`done`/`void`),
  claim and waiting. Its completion is recorded by `task finish --checked ...`; its history
  record is the task outcome.
- A **handoff** belongs to the task the next session should take, not to the task the writer is
  leaving. `handoff new <task>` still requires an open task held by the writer; that task is the
  continuation target. The successor claims that task (`task claim`/`adopt`), which claims its
  pending handoff. There is no done-task closing handoff and no `next_task` field.
- **Continue the same task:** write a due handoff on the open task and yield; the successor claims
  the task and receives the handoff.
- **Finish task A and hand off task B:** while holding A, create and claim B; write B's handoff
  (including A's outcome and the next work); `task finish A --checked ...`; yield or leave B for
  the successor to adopt. A is done cleanly and B carries the baton.
- **Clean finish with no next task:** finish the task without a handoff. If "deciding the next
  work" is itself the next unit, create a task for it; do not attach an open-ended handoff to a
  finished task.
- **Multiple next tasks:** create/claim each next task and write its own handoff if it needs one.
  A session may hold more than one task during this handoff step; that is expected.
- **One pending handoff per task:** writing a new pending handoff for a task supersedes the old
  pending one with dismissal reason `superseded`; the old record remains in history. This removes
  the hidden multiple-pending case.
- **No direct handoff claim:** remove the `handoff claim` command. A handoff becomes claimed only
  when the target task is claimed or adopted; a handoff cannot be acknowledged without ownership
  of the task. `handoff dismiss` remains for retiring a pending target.
- **`task finish` refuses to strand a pending handoff:** if the task itself still has a pending
  handoff, finish fails with a message to move handoff notes to the next task or dismiss them.
  `task cancel` continues to dismiss the task's pending handoff.
- **Views show the relation:** current and history handoff lines name their target task
  (`for TSK...`), so the continuation target is visible; history claimed handoffs keep the task
  relation.
- **No new protocol, field or tool:** the existing `task` and `handoff` records suffice. Existing
  records remain valid; no rewrite is required.
- **Migration of the current umbrella:** claim the old task (which claims its pending handoff),
  create and claim the next task(s), write their handoff(s), finish the old task with evidence,
  and release the next task(s) to the successor. Historical handoffs remain attached to the old
  task and are not rewritten.

This is a proposed direction, not an approved change. Open questions are listed under
`Revisit when`.

## Rationale

- Research consistently puts the handoff on the remaining work and the outcome on the finished
  work. Attaching the handoff to the finished task is what forces the task to stay open.
- A task is already the unit with a Done when and a claim. Making the next task the handoff target
  reuses that ownership and claim machinery; the receiver's task claim is the handoff receipt.
- The alternative of a done-task closing handoff plus `next_task` adds a second claim path, a
  special terminal-task pending state and a taskless transition gap. The forward model has none
  of those.
- A session-level or global handoff loses the task relation and parallel task handoff; a new
  workstream protocol is a larger layer than the current workspace needs. The next task can carry
  the baton without either.
- Keeping the existing records means no schema migration and no rewriting of history while the
  workflow and invariants change.

## Consequences

- The handoff protocol loses the direct claim command; task claim/adopt become the only receipt
  path and must claim the pending handoff of the target task. Tests, e2e, STM and protocol READMEs
  must change accordingly.
- The handoff view and history show task relations; the task/handoff protocol READMEs and
  guidance describe the forward workflow and the rule that a handoff is for the next task.
- `handoff new` gains a one-pending invariant and supersedes a prior pending handoff; `task finish`
  gains a pending-handoff guard; `task cancel` keeps its dismissal behavior.
- `state check` validates one pending per task, pending targets that are open, resolvable task
  relations and the claim rules.
- The current open task can be closed at a natural boundary without a new field: create the next
  task(s), write their handoff(s), finish the old task, and hand over the new tasks.
- No new tool, protocol, optional capability or area is introduced. No records are migrated or
  rewritten.

## Revisit when

Open questions for the owner before acceptance:

- Is a forward handoff (handoff targets the next task; task finish records the old outcome) the
  right core rule?
- Remove direct `handoff claim` entirely and make task claim/adopt the only receipt path?
- When a task already has a pending handoff, should a new handoff auto-supersede it (proposed) or
  refuse until it is explicitly dismissed?
- Should `task finish` refuse to strand a pending handoff (proposed), and should `task cancel`
  keep auto-dismissing it?
- When no next task is defined, is "finish without a handoff" acceptable, or is a separate
  workstream/final-handoff concept needed?
- Should current/history handoff lines show `for TSK...` (proposed)?
- Should multiple tasks held by one session be documented as normal for the finish-and-hand-off
  step, or should a claim limit be introduced?

Revisit this decision if:

- a long-lived objective must be handed off when no next task exists yet (consider a workstream or
  final-handoff record);
- multiple concurrent sessions need handoff scope beyond a single task;
- task outcomes and handoff notes need separate generated views or receipts; or
- the host exposes durable task ownership that makes claim/transfer redundant.
