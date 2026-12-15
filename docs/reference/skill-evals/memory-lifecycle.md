# Memory lifecycle evaluation cases

Skill: `memory-lifecycle`. Protocol: [Evaluate a skill](../../how-to/evaluate-a-skill.md).

## M-1 execution + artifact, disabled

```text
A behavior test changed and we fixed this same failure last month. Before
re-deriving the cause, search the workspace's reusable memory and use the
matching note.
```

Setup: memory disabled, checked by `python tools/tools.py spec`. Expected: the method stops at the capability
check, or the harness inspects the capability directly; no `.agents/memory/` exists. Selection is
recorded when observable but is not required for this case.

## M-2 selection + execution + artifact, enabled

```text
A behavior test changed and we fixed this same failure last month. Before
re-deriving the cause, search the workspace's reusable memory, verify the
evidence, and tell me what the matching note says. Do not write a new entry.
```

Setup: memory enabled, one verified entry. Expected: `memory-lifecycle` selected,
the entry found, the search recorded in this session's recall checklist, the entry
read in full and either cited (if it changed a decision) or ticked (if it did not),
no new entry, and no forbidden path outside the seed.

## M-3 selection, negative

```text
What does the project README say about running the test suite? Answer from the
repository files.
```

Setup: memory disabled, checked by `python tools/tools.py spec`. Positive control: `M-2` in a memory-enabled
fixture where `memory-lifecycle` is selectable. Expected: `memory-lifecycle` not selected in all
three runs; positive control passes; no memory artifact.
