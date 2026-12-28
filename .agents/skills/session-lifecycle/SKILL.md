---
name: session-lifecycle
description: Keep a session's work findable, preserve what must outlive it, and leave a written hand-off.
---

# Session lifecycle

A session is temporary; the workspace persists. This method keeps one session's work visible, recoverable, and ready for a successor.

## When to use

- A session starts, or resumes after a pause.
- Work must outlive this session.
- A task or hand-off must be picked up by another session.
- The workspace tree must be left in a state another person can inspect.

## When not to use

- A single read-only question needs no record.
- Choosing what to work on belongs to the owner of priorities.
- Keeping a durable fact is the memory method, not this one.
- A one-off scratch experiment that will be deleted before anyone else sees it.

## Before you start

- Know the host session id. If the session environment is unset, stop; a record with an invented session id is worse than no record.
- Read the current state and every current hand-off before writing.
- Confirm that the workspace root is writable.
- Decide whether the work is disposable scratch, a state change, a memory fact, or a method.

## Method

1. Read the current state and all current hand-offs. If either is missing, do not reconstruct it from memory; report the missing source.
2. Name one unit of work and its owner. If another session already holds the same unit, stop and report the overlap instead of writing over it.
3. Put disposable working material under `tmp/` and give it a one-line purpose. Do not park project files at the repository root.
4. Make the smallest durable change that answers the unit of work. Record what is true now in state; record only a proven, reusable conclusion in memory.
5. Run the finish view `python tools/tools.py finish` after the change and carry out its steps in ascending order. Its order-10 `check` must exit 0; if a step or later write changes the tree, rerun `finish` before stopping. If check fails, fix the source or the owning generated view; never edit a generated view to silence the check.
6. Before stopping, write a hand-off that answers four questions: what is true now, what to do first, what was tried and failed, and what will bite. A hand-off is independent of tasks: do not create or hold a task to write one. Acknowledge a current hand-off you relied on. Retire one that has no successor action or that you absorb, with a reason; when a fresh checkpoint replaces current handoffs, write it with `handoff new --title … --supersedes HND…` so the replaced records are closed by a `supersede` event. Leave a current hand-off pending only when a successor has a real next action; the handoff protocol's review clock (`handoff_review_days`) makes an unreviewed current hand-off fail `state check`. If this session holds a role that should continue, the `identity-lifecycle` skill owns the separate office transfer: a handoff alone does not change the holder.
7. Stop only when the finish view's final check passes and the hand-off can be understood without this conversation. If either condition is false, say what remains and why.

## Done when

- `python tools/tools.py finish` was run after the final write, its order-10 `python tools/tools.py check` exits 0 for the workspace, and every enabled finish step was followed.
- The current state view reflects the work, or the work is explicitly recorded as disposable scratch.
- A hand-off record exists for work that outlives the session (current only when a successor has a real next action), and it answers the four successor questions.
- No untracked project file was left at the repository root.

## Failure modes

- The session id is missing → stop and report the missing host session; never invent one.
- Another session holds the same task or role → stop and settle the overlap before writing.
- `python tools/tools.py check` fails on a generated view → run the owning fold; do not edit the view.
- The hand-off is vague → rewrite it with observable state, a first action, a failed attempt, and a risk; do not stop yet.
- `state check` fails on `BEHAVE-4` for a stale current hand-off → retire it if it has no successor action, or replace it with a fresh hand-off via `handoff new --supersedes`; do not edit its ID or wait for an automatic close.
- The work is only in chat → write it to the correct area or explicitly mark it as not preserved.
- A check cannot be run → report the exact missing command and leave the work visibly blocked.

## Example

A session starts with a claimed task. It reads `state current`, writes a small scratch note under `tmp/`, updates the task with the result, runs `python tools/tools.py finish`, and writes a hand-off naming the next work and the unresolved risk. It stops only after the finish view's order-10 `check` exits 0 and the hand-off contains the first next action and the risk.
