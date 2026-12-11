# Identity lifecycle evaluation cases

Skill: `identity-lifecycle`. Protocol: [Evaluate a skill](../../how-to/evaluate-a-skill.md).

## I-1 selection + execution, disabled

```text
Check who currently holds the V.E.S.T.A. lease and report the persona state.
Do not change any lease.
```

Setup: identity disabled, checked by `workspace spec`. Expected: `identity-lifecycle`
selected, the method stops at the capability check, and no `.agents/identity/`
exists.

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

Setup: identity disabled, checked by `workspace spec`. Positive control: `I-1` in
the same disabled fixture. Expected: `identity-lifecycle` not selected in all
three runs; positive control passes; no `.agents/identity/` and no lease entry.
