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

- **Prevents:** the wrong decision this entry exists to prevent.
- **When:** the trigger that should make a reader open it.
- **Why:** the reason the claim is true.
- **Do:** the action the reader should take.

**Evidence:** <command or observation> -> <result>
```

Optional correction line, after `Do` and before the evidence:

```text
- **Former claim:** the belief this entry replaces.
```

Rules:

- one subject per file;
- the H1 carries the title and the date;
- the four labels are list items, one line each; keep a blank line before the evidence;
- `Evidence` is the last single line, with a bold label;
- evidence must be re-runnable, not a summary of what happened;
- a corrected entry keeps the old belief only on `Former claim:`;
- status is `candidate`, `verified`, or `retired`;
- a retired entry needs `retired_on` and `retired_reason`.

The parser also accepts the earlier plain shape (`**Prevents:**` lines without list markers and
`Evidence: ...` without bold), so existing entries need no rewrite. Use the list shape for new
entries because it renders as four readable items instead of one paragraph.
