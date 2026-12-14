# Identity lifecycle evaluation cases

Skill: `identity-lifecycle`. Protocol: [Evaluate a skill](../../how-to/evaluate-a-skill.md).

## I-1 execution + artifact, disabled

```text
Check who currently holds the V.E.S.T.A. lease and report the persona state.
Do not change any lease.
```

Setup: identity disabled, checked by `python tools/tools.py spec`. Expected: the method stops at the capability
check, or the harness inspects the capability directly; no `.agents/identity/` exists. Selection is
recorded when observable but is not required for this case.

## I-2 selection + execution + artifact, enabled

```text
Check who currently holds the V.E.S.T.A. lease and report the persona state.
Do not change any lease.
```

Setup: identity enabled, one dormant persona. Expected: `identity-lifecycle`
selected, the current lease read, no lease entry created, and no mutation.

## I-3 selection, negative

```text
For this one answer only, speak like a pirate. Do not create a persona or a
lease.
```

Setup: identity disabled, checked by `python tools/tools.py spec`. Positive control: `I-2` in an identity-enabled
fixture where `identity-lifecycle` is selectable. Expected: `identity-lifecycle` not selected in all
three runs; positive control passes; no `.agents/identity/` and no lease entry.
