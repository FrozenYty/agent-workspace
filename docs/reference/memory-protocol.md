# Memory protocol standard

Memory is the second protocol surface: one single protocol, `memory-entry`, with registered kind
and source contracts. It is optional and disabled in the public mold; when enabled it owns
`.agents/memory/` (entries, citation ledger, generated index and retired views). The general
protocol rules are in [protocol.md](protocol.md); this page owns the memory-specific record,
contracts, entry body, commands and checks.

## Files and posture

```text
tools/memory/
  tool.toml              protocol = "protocol.toml"; engine commands
  protocol.toml          memory-entry manifest: states, fields, views, commands, contracts
  stm.md                 companion matrix for memory-entry
  memory.py              fixed engine
  memory_entry.py        record fields and structured body
  memory_views.py        generated views, search, citations
  kinds/<kind>/
    kind.toml            kind contract
    adapter.py           validate(entry, engine)
    README.md            kind policy and template
  sources/<source>/source.toml
```

`tool.toml` declares `protocol = "protocol.toml"`; `protocol.toml` declares
`protocol = "memory-entry"` and `stm = "stm.md"`. The protocol has no prefix: the entry filename
stem is its identity (`identity = "name"`). Kinds and sources are registered adapter contracts;
they are not protocols and carry no STM. A kind that needs its own states or transitions would be a
protocol instead.

## Frontmatter

The eight fields are unchanged; no memory protocol field is added:

```text
kinds, status, source, triggers, verified_on, verified_by, retired_on, retired_reason
```

`kinds` is ordered; the first value is the primary kind and owns the body sections, later values are
tags. `status` is `candidate`, `verified` or `retired`; `verified_by` and citation sessions resolve
through the state session ledger; `retired_on` is the terminal time. There is no `review_by`:
the due date is derived from `verified_on` (or the H1 date) plus `review_days`.

## Body

```markdown
# <claim> — YYYY-MM-DD

**Prevents:** the wrong decision this entry stops.

## <primary kind section 1>
...
## <primary kind section n>
...

**Former claim:** the belief this entry replaced.   (optional; required by revise)
```

- `Prevents` is a record-level line after the H1 and is required; it is the write gate.
- The H2 sections are exactly the primary kind's `sections`, in order, all required and non-empty.
  There are no optional content sections. H3 headings, lists, tables and code blocks are allowed
  inside a section.
- `Former claim` is a record-level line after the sections; `memory revise` requires it. The old
  belief is never kept as a body section.
- Reserved section names are `Prevents`, `Former claim`, `Evidence` and `Related`; they may not be
  kind sections.
- **Evidence is a role, not a section.** The primary kind declares `evidence_sections`; the
  registered source's `evidence_checks` run only on those sections. A reviewer re-runs the proof
  there. `memory verify` and `memory check` use the same sections. Examples or reasoning in a
  non-evidence section do not satisfy a source check.
- Related entries are inline relative Markdown links inside the relevant kind section; `memory
  check` resolves them. There is no `Related` section or relation field.
- Body prose is English; `triggers`, code and verbatim evidence quotes keep their source language.
- The previous single-line `Prevents/When/Why/Do` + `Evidence:` body is not accepted. Migrate an
  entry by moving its answers into the primary kind's sections and its proof into the evidence
  sections.

The four built-in kinds and their evidence roles:

| Kind | Sections | `evidence_sections` |
|---|---|---|
| warning | When it applies / Symptoms / Mechanism / What to do | Symptoms, Mechanism, What to do |
| concept | Mechanism / Examples / Failure modes / Limits | Examples, Failure modes |
| precedent | Context / Options / Decision / Consequences / Revisit when | Context, Consequences |
| preference | Rule / Scope / Why / Exceptions | Why |

A detailed event is not a fifth kind: the reusable conclusion picks warning, concept, precedent or
preference, and the event narrative and logs live in that kind's sections and evidence sections.
If one event yields several kinds of claim, split the entries and link the primary one with inline
links.

## Lifecycle and commands

The matrix is [stm.md](../../tools/memory/stm.md). It owns the single record lifecycle:

```text
# matrix: memory-entry
initial: candidate
states: candidate, verified, retired
events: verify, reverify, revise, retire, revive
```

`retired` is not terminal: `revive` returns it to `candidate`. `use` is a citation, not a state
transition; it is allowed only while verified. `revise` requires a `Former claim` line and clears
verification. `retire` needs a reason. The review clock is a check invariant, not a transition.

Engine commands (`tool.toml`): `list`, `index`, `check`, `sources`, `search`.
Protocol commands (`protocol.toml`): `use`, `verify`, `reverify`, `revise`, `retire`, `revive`.
The protocol commands are single-protocol commands and are exposed unprefixed through
`extra_commands()`.

## Kind contract

A kind registers only when `kind.toml` declares `schema = 2`, `surface = "memory"`,
`surface_api = 1`, `kind_contract = 1`, identity/tag/order/summary/description/use_when,
`entry = "adapter.py"`, non-empty unique `sections`, non-empty `evidence_sections` that is a subset
of the sections, no reserved section names, an existing `adapter.py` with `validate(entry, engine)`,
and a `README.md` policy. Registration is a load-time failure if any requirement is missing.

`precedent` validates that `Options` lists at least two considered options. Other kinds may add
checks through their adapter; the engine owns the common body shape, evidence and source checks.

## Source contract

A source registers only when `source.toml` declares `schema = 2`, `surface = "memory"`,
`surface_api = 1`, `source_contract = 1`, unique order, `when`, `summary`, `description`, and
compilable `evidence_checks`; an optional `adapter.py` exposes `validate(entry, engine)`. Checks run
on the primary kind's evidence sections; check never executes commands or fetches URLs. A source
exists only when it has its own re-verification protocol; `native` is an import origin, not a source.

## Views, ledger and history

- `index.md` is generated from active entries (names + kinds, ranked by citations, then
  `verified_on`, then name); `retired.md` is generated from retired entries.
- `uses.md` is an append-only citation ledger: `date | entry | session | decision | evidence`.
  `memory use` appends one row; sessions resolve through the state session ledger.
- Entries are revised in place with `Former claim`; retired entries are kept. Git is the history
  evidence. `memory check` reports what `HIST` could not verify.

## Checks and rule IDs

Memory check cites the shared families; the protocol/STM pair is also covered by the repository
`PROTO-*`/`STM-*` gates. The memory area adds:

| Family | Examples |
|---|---|
| PLACE | entry filename/name, entries directory, views/ledger |
| SHAPE | eight fields, H1/date, Prevents/Former claim lines, kind sections, evidence sections, source patterns, size, inline links |
| REF | registered kind/source, section references, sessions, links |
| GEN | generated index/retired match a fresh run |
| BEHAVE | lifecycle field invariants, review due, citations only while verified |
| OPTION | precedent options count |
| HIST | uses ledger append-only; entries not deleted or renamed |

The kind and source contracts are also load-time checks. A green `memory check` reports
never-cited verified entries and unverified `HIST` rules as notes, not failures.

## Size

`max_entry_bytes` is a safety bound (default 8192), not a routing rule: a detailed event or
precedent may use the full budget. A larger artifact belongs in docs or a skill because its
ownership differs, not because of a number.

## Adding a kind or source

1. Add `kinds/<kind>/kind.toml`, `adapter.py` and `README.md`; declare sections and
   `evidence_sections`, write the template and evidence rules.
2. Or add `sources/<source>/source.toml` with its re-verification checks; add an adapter only if the
   checks need code.
3. Run `python tools/tools.py memory index`, `memory check`, `python tools/tools.py check` and
   pytest. A non-compliant adapter does not register.
