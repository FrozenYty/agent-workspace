# Memory entry shape

Use this shape when authoring a new memory entry or correcting an existing one. The memory tool
owns the exact field set and the kind contracts; the kind's own `README.md` owns its sections and
evidence sections.

```markdown
---
kinds: warning
primary_kind: warning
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

## When it applies
...

## Symptoms
...

## Mechanism
...

## What to do
...
```

Optional correction line, after the last section:

```text
**Former claim:** the belief this entry replaces.
```

Rules:

- one subject per file; the H1 carries the claim and the date;
- `kinds` lists every kind in strict kind order; `primary_kind` is required, must be one of `kinds`,
  and owns the body and evidence sections; the other kinds in `kinds` are tags only and are not validated by
  their adapters;
- `Prevents` is a record-level line after the H1; it is the admission gate;
- the H2 sections are exactly the primary kind's sections, in order, all non-empty;
- no optional content sections; H3 headings, lists, tables and code blocks are allowed inside a
  section;
- no `Evidence` section: the source checks the kind's declared `evidence_sections`, and the
  reviewer re-runs the proof there;
- related entries are inline relative Markdown links in the kind sections; check validates them;
- a corrected entry keeps the old belief only on `Former claim:`; `memory revise` requires it;
- status is `candidate`, `verified`, or `retired`;
- a retired entry needs `retired_on` and `retired_reason`.

The body prose is English; trigger words, code and verbatim evidence quotes keep their source
language. The older `- **Prevents:** ... - **When:** ...` and `**Evidence:** ...` body is not
accepted; move its answers into the primary kind's sections and its proof into the evidence
sections.

## Kinds at a glance

| Kind | Sections | Evidence sections |
|---|---|---|
| warning | When it applies / Symptoms / Mechanism / What to do | Symptoms, Mechanism, What to do |
| concept | Mechanism / Examples / Failure modes / Limits | Examples, Failure modes |
| precedent | Context / Options / Decision / Consequences / Revisit when | Context, Consequences |
| preference | Rule / Scope / Why / Exceptions | Why |

`precedent` must list at least two options. `preference` must state its exceptions explicitly
(`None` when there are none). Each kind's full policy lives in
`tools/memory/kinds/<kind>/README.md`.
