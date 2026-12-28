---
name: state-transition-matrix
description: Specify a stateful behaviour as a complete event-by-state matrix with explicit guards, actions, and terminal states.
---

# State transition matrix

A state-transition matrix is the specification of one stateful region. The matrix is the structural source; the explanatory sections give it meaning to the next reader.

## When to use

- A behaviour has named states, events, and rules that depend on its history.
- A lifecycle needs a complete, reviewable specification.
- A protocol, role, queue, or workflow must answer "what happens in every case?"
- A state machine is small enough to be read as one region, or can be composed from regions.

## When not to use

- The behaviour has no state that survives an event.
- A one-shot script or a pure function is enough.
- The real difficulty is ownership, permissions, or data shape, not state.
- The matrix would be invented before the states and events are understood.

## Before you start

- Name the one region this matrix specifies.
- List every state that the region can be in.
- List every event that can reach the region.
- Declare the initial state and the terminal states.
- If two people disagree on the state or event vocabulary, stop and settle that vocabulary first.

## Method

1. Name one region and write its purpose in one sentence. If the sentence contains "and then", split the matrix or use composition.
2. List the states and events. Keep state names about condition, not actions; keep event names about what the world does.
3. Choose the initial state and mark terminal states. A non-terminal state with no exit is unfinished.
4. Fill one cell for every state and every event: transition, internal action, ignored `/`, impossible `✗`, or a guarded transition. Never leave a cell blank.
5. Write `States`, `Events`, `Guards`, and `Invariants` explanations around the matrix. The table carries structure; the prose carries meaning.
6. Check coverage: every event column has a decision in every state; every non-terminal state has at least one exit; the initial state is a row.
7. Write the file in the matrix format in `references/format.md`, then run `python tools/tools.py check`, which validates the matrix.

## Done when

- The matrix has one row per state and one column per event.
- The initial state is explicit and appears as a row.
- Every terminal state is marked, and every non-terminal state has an exit.
- No cell is blank; ignored and impossible cells are explicit.
- States, events, guards, and invariants are explained, not just encoded.
- The owning check parses the matrix without a structural problem.

## Failure modes

- A blank cell appears → stop; it is an undecided rule, not an empty detail.
- An event has no column → add it or remove the claim that it can occur.
- A non-terminal state has no exit → add an exit or mark it terminal honestly.
- Two state names describe the same condition → merge them or split the region.
- The matrix is too large to read → split by region and compose with `parent`, `parallel`, or `invokes`; do not hide the structure.
- A table is copied without its explanatory sections → add States, Events, Guards, and Invariants before review.

## Example

For a role with one holder:

```text
initial: vacant

| state \ event | assume | release | recover |
|---|---|---|---|
| vacant (initial) | [session unbound] assume() → active | ✗ | ✗ |
| active | ✗ | [holder] release() → vacant | [other session; owner asked] recover() → active |
```

The matrix is only complete when it also states what `vacant` and `active` mean, who may release,
who may recover, and which events are impossible.

## Resources

| Resource | Use when |
|---|---|
| `references/format.md` | Writing the matrix file, checking boundaries, or reviewing its exact syntax. |
