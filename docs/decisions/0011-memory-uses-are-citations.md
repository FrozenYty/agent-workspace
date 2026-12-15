# 0011 — Memory uses are citations

- **Status:** Superseded
- **Date:** 2026-12-09
- **Supersedes:** —
- **Superseded by:** 0029

## Context

The old `uses` field was a hand-written counter. It required remembering to increment it, had
no evidence, and its index rank went stale. Reading an entry and letting it change a decision
are different events; a recall count is not a use count.

## Decision

A use is a citation, stored append-only in `.agents/memory/uses.md`:

```text
| date | entry | session | decision | evidence |
```

- `memory use <entry> --decision ... --evidence ...` is the only way to record a use.
- Only a verified, active entry may be cited.
- Citation count is derived; `index.md` ranks active entries by citation count, then
  `verified_on`, then name.
- `memory check` reports verified entries that were never cited as a note, not a failure.
- There is no consult/read log and no automatic inference of use. A use that was not cited is
  simply uncited; the system does not claim to measure it.

## Rationale

- A citation names the decision it changed; that is auditable.
- Derived counts cannot go stale in a field; the ledger is the evidence.
- Recall and use are different events; merging them would produce a flattering, false metric.

## Consequences

- `uses.md` survives retirement and revival; a revived entry keeps its history.
- Index order changes when a citation is added; no manual rank edit exists.
- Missing citations undercount; the system accepts that instead of inventing telemetry.

## Revisit when

- A decision artifact can provide a machine-verifiable citation without a separate command, or
  a read event becomes a first-class, honest measure.
