---
name: subagent-workflow
description: "Use when delegating independent work to subagents — write exact briefs and acceptance checks, keep write scopes disjoint, review worker evidence, and integrate as lead."
---

# Subagent workflow

A subagent gives a second context, not a second owner. This method starts after the lead has chosen
to delegate. It makes the delegation reviewable, keeps rework local, and leaves one lead accountable
for the final result.

## When to use

- The lead has already chosen to use two or more subagents or parallel workers.
- The work can be separated into artifacts with disjoint write scopes.
- Each piece has an exact output and an acceptance check the lead can re-run.
- A fresh context is cheaper than carrying the whole conversation into every piece.

## When not to use

- The question is only whether to parallelize. That is a planning decision, not this method.
- No subagent capability exists.
- Two pieces need the same file or shared mutable state.
- The work is too small for the coordination and review cost.
- Acceptance cannot be stated, so no worker result can be reviewed.

## Before you start

- Name one lead. The lead owns review, rework, integration, the final check and the commit.
- Freeze the requirements the user has already stated. Do not reopen them during execution.
- Define the final artifact and an exact acceptance check for every task: a command, a byte
  comparison or a literal block. A prose summary is not acceptance.
- Give every task exactly one writer and a disjoint write scope.
- State the lead's decision authority and the escalation boundary before launch.
- Cap the number of concurrent workers at what the lead can actually review.
- Agree the review rounds and the stop rule before launch.

## Method

1. Freeze the delegation contract: goal, inputs, non-goals, already-agreed requirements,
   constraints, final artifacts and acceptance. The contract is the user's decision, not a draft to
   renegotiate.
2. Write one self-contained brief per task: goal, input, write scope, output, acceptance,
   dependencies and authority. A worker must not need the lead's hidden conversation to execute it.
3. Define the review before launching: who reviews, how findings are stated, how many rework rounds
   are allowed, and which decisions belong to the lead or the user.
4. Launch independent tasks in parallel. While they run, the lead works only on non-overlapping
   preparation or verification.
5. Collect evidence from each worker: artifact, diff, self-test result and stated risks. A summary
   is not evidence.
6. Review the real tree against the frozen brief and acceptance. A finding names the file, line,
   severity and the smallest expected correction. Assume the work is wrong until the check passes.
7. Rework locally. A missed agreed requirement, a worker error or a reversible implementation
   choice is the lead's to fix, reassign or sequence. Do not ask the user to resolve lead work.
8. Re-run the acceptance check after every rework. Stop after the agreed rounds; if the work is
   still wrong, the lead fixes the last mile and says so.
9. Integrate the accepted artifacts, resolve overlaps, run the final check, and commit as the lead.
   No worker owns the final diff.
10. Stop every worker, clear the task state, and record what was reworked or escalated. Do not leave
    a background worker or task behind.

## Rework and escalation

The lead owns the loop between review and acceptance. Ask the user only when the decision is outside
the lead's authority or cannot be derived from the frozen contract:

- the requirement is contradictory or genuinely ambiguous;
- the decision changes scope, acceptance, priority or cost;
- the choice is irreversible or unusually expensive;
- the user holds a value judgment the contract does not contain.

Do not ask the user:

- to repeat a requirement already in the brief;
- to choose an implementation detail, formatting choice or test fix;
- to decide whether a worker's missed acceptance must be fixed;
- for permission to do the rework the lead already owns;
- to resolve a worker failure the lead can retry, reassign or fix.

An escalation is one decision request, with options, the lead's recommendation and the work blocked
on the answer. A status report is not a question.

## Done when

- Every task has its exact artifact and a passing acceptance result.
- No two workers wrote the same scope and no worker is still running.
- Every review finding is closed, or explicitly escalated with a decision request.
- The lead re-ran the final check on the real tree and it passes.
- The lead reviewed, integrated and committed the final diff.
- No requirement already agreed with the user was reopened.

## Failure modes

- The brief is ambiguous and the lead asks the user to define basic work.
- Two tasks share a write scope and one worker overwrites the other.
- A worker returns a green self-test while the real tree fails.
- The lead forwards a contract miss to the user instead of reworking it.
- The lead reopens a requirement the user already fixed.
- A rework loop runs without a stop rule.
- A worker expands its scope and the lead integrates the extra work.
- The lead edits a worker's scope while the worker is running.
- A worker commits the final diff or the lead skips the final check.
- The lead reports findings without assigning or performing the rework.

## Example

A lead gives three workers disjoint documentation files and exact byte acceptance. One worker
returns a file with a stale heading. The heading was already specified in the brief, so the lead
returns the finding to that worker, waits for the corrected file, re-runs the byte check and commits.
The user is not asked which heading is correct.
