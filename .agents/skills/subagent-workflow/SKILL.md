---
name: subagent-workflow
description: "Use subagents for independent parallel workstreams — give each a self-contained task and disjoint write scope, then integrate and review the results yourself."
---

# Subagent workflow

A subagent gives you a second context, not a second owner. This method splits separable work, runs it in parallel, and keeps one lead responsible for integration, review, and the final check.

## When to use

- The work splits into independent pieces that can run in parallel.
- Each piece has a clear input, output, write scope, and acceptance check.
- A fresh context is cheaper than carrying this conversation into every piece.
- The result can be reviewed and integrated by one lead.

## When not to use

- The work needs a continuous design dialogue or judgment calls that change the next question.
- Write scopes cannot be separated without conflicts.
- The acceptance check cannot be stated, so the result cannot be reviewed.
- One agent can finish the whole task faster than the coordination overhead.
- No subagent capability exists; do the work directly instead of simulating a team.

## Before you start

- Confirm that subagents are available. If they are not, stop this workflow and work directly.
- Name one lead. The lead owns integration, the final check, and the commit.
- Define the final artifact and the acceptance check before splitting the work.
- State acceptance as an executable check or exact expected artifact. A prose count is ambiguous; prefer a command or a literal block.
- Give every task a disjoint write scope. If two tasks need the same file, they are one task or must be sequenced.

## Method

1. Decide whether the work is genuinely parallel. If not, do it directly.
2. Write one task per independent piece: goal, input, write scope, output, acceptance, and dependencies.
3. Assign one writer per write scope. Never let two workers edit the same file or directory concurrently.
4. Give each subagent a self-contained prompt. It must not depend on this conversation's hidden context or on reading the lead's mind.
5. Launch independent tasks in parallel. While they run, the lead works only on non-overlapping integration or verification.
6. Collect the artifact, diff, self-test result, and stated risks from each worker. A summary is not evidence.
7. Re-run the acceptance check on the real tree yourself. Do not accept a worker's green result as the final result.
8. Review adversarially in a fresh context: assume the work is wrong and find the file, the line, the severity, and the smallest correction.
9. Integrate, resolve overlaps, run the final workspace check, and commit as the lead. The lead owns the final diff.
10. Stop after the agreed review rounds. If the work is still wrong, the lead fixes it and says so.

## Done when

- Every task has a complete artifact and an acceptance result.
- No two workers wrote the same scope, and no worker is still running.
- The lead re-ran the final check on the real tree and it passes.
- The final diff is reviewed, integrated, and committed by the lead.
- Rejected work has file-and-line findings, not vague feedback.

## Failure modes

- Two tasks share a write scope → stop and re-split the work before launching.
- A worker returns a green self-test but the real tree fails → reject the result and fix the gap.
- A task depends on another in a cycle → split it or run the cycle serially.
- A worker expands its scope → send it back to the task statement; do not integrate the extra work.
- The lead edits a worker's scope while the worker is running → stop one writer before continuing.
- No subagent capability exists → work directly; never invent a worker or a team.
- Coordination costs more than the work → stop the workflow and finish it yourself.

## Example

A lead splits a documentation change into three disjoint scopes: reference pages, tests, and a README index. Three subagents work in parallel from self-contained prompts. The lead reviews the returned diffs, finds that one worker touched a shared navigation file outside its scope, sends it back, re-runs the check on the real tree, and commits only after the scopes are clean. The final commit is the lead's, not any worker's.
