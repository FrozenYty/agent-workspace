# Memory — policy

Memory is the agent's optional, portable semantic memory: dated conclusions with evidence that
prevent a wrong decision. It is not state, not a decision log, not a method library and not a
project fact store.

The area exists only when `[tools.memory].enabled = true`. When disabled, the tool is not
discovered and this area is not checked or read.

## Shape

```text
.agents/memory/
  README.md
  INDEX.md        generated: active entries, ranked by citations
  RETIRED.md      generated: retired entries
  entries/        all entries, flat
  uses.md         append-only citations
```

- Entries are never deleted; retirement is a status.
- `entries/` is the complete set; the view decides which entries are active.

## Entry fields

```yaml
kinds: warning, concept
status: candidate
source: agent
triggers: black frame | photos come out black
verified_on: null
verified_by: null
retired_on: null
retired_reason: null
```

- `kinds`: one or more registered kinds, primary first.
- `status`: `candidate | verified | retired`.
- `source`: a registered source adapter; evidence shape is owned by that adapter.
- `triggers`: the words a reader would actually search with, separated by `|`.
- `verified_on` / `verified_by`: date and session of the last evidence re-run.
- `retired_on` / `retired_reason`: retirement, only when retired.

The current kinds and sources are generated views, not lists in this page:

```text
workspace spec memory
workspace memory sources
```

## Body

```markdown
# <claim, usable on its own> — YYYY-MM-DD

**Prevents:** <the wrong decision this stops>

**When:** <when it applies / how to recognize the situation>

**Why:** <mechanism, or why the choice beats its alternatives>

**Do:** <what to do instead / chosen option / preferred behavior>

Former claim: <only when correcting>

Evidence: `<single line; source adapter decides its shape>`
```

- No `##` sections, no tables.
- The four bold labels are required, in order.
- `Former claim` is required when revising.
- `Evidence` is the last non-empty line, single line.
- Entry size is capped by `[tools.memory].max_entry_bytes`.

## Lifecycle

| State | Event | Target |
|---|---|---|
| candidate | verify(evidence, session) | verified |
| verified | reverify(evidence, session) | verified |
| verified | revise() | candidate |
| candidate / verified | retire(reason) | retired |
| retired | revive() | candidate |
| verified (active) | use(decision, evidence) | unchanged; citation |

- `revise` requires a `Former claim` line and clears verification.
- `retire` keeps the last verification as history if there was one.
- `revive` clears retirement and verification; the entry must be verified again.
- No state is deleted; git is the archive.

## Review

An active entry is due when:

```text
today >= (verified_on or H1 date) + review_days
```

Dates are local calendar days; the due day fails `memory check`. Retired entries have no due.
The boundary is inclusive: a 30-day interval is due on day 30, not day 31.

## Citations

`uses.md` is append-only:

```text
| date | entry | session | decision | evidence |
```

`memory use` requires a verified active entry. Citation count ranks the active index; it does
not change entry status. Never-cited verified entries are reported as a note, not a failure.

## Views

- `INDEX.md` lists active entries; order is citation count, then `verified_on`, then name.
- `RETIRED.md` uses the same grammar, with `· retired on YYYY-MM-DD`.
- The Legend is generated from the installed kinds; it is never hand-written.

## Commands

```text
workspace memory list [--retired]
workspace memory index
workspace memory check [--all]
workspace memory sources
workspace memory search <word>...
workspace memory use <entry> --decision ... --evidence ...
workspace memory verify <entry>
workspace memory reverify <entry>
workspace memory revise <entry>
workspace memory retire <entry> --reason ...
workspace memory revive <entry>
```

There is no `memory new` and no `memory import`. Entries are authored by hand; native memory is
imported only during specialization, and the imported claim must map to its original source.
