# Memory entry shape

Use this shape when authoring a new memory entry or correcting an existing one. The memory tool owns the exact field set; this is the minimal working form.

```markdown
---
kinds: warning
status: candidate
source: agent
triggers: test | lifecycle
verified_on: null
verified_by: null
retired_on: null
retired_reason: null
---

# A short title — YYYY-MM-DD

**Prevents:** the wrong decision this entry exists to prevent.
**When:** the trigger that should make a reader open it.
**Why:** the reason the claim is true.
**Do:** the action the reader should take.

Evidence: <command or observation> -> <result>
```

Optional correction line, after `Do` and before the evidence:

```text
Former claim: the belief this entry replaces.
```

Rules:

- one subject per file;
- the H1 carries the title and the date;
- `Prevents`, `When`, `Why` and `Do` are one line each;
- evidence must be re-runnable, not a summary of what happened;
- a corrected entry keeps the old belief only on `Former claim:`;
- status is `candidate`, `verified`, or `retired`;
- a retired entry needs `retired_on` and `retired_reason`.
