---
name: memory-lifecycle
description: "Optional capability. Use before re-deriving a recurring failure or after a correction — search evidence-backed notes, verify the evidence, write one reusable claim, and review citations before stopping."
---

# Memory lifecycle

Memory is a small, evidence-backed store that outlives a session. This method keeps it worth consulting: search before deriving, admit only what prevents a wrong decision, verify what is kept, and retire what no longer holds.

## When to use

- A problem looks familiar, and a previous session may already have answered it.
- You were corrected by the user, a failing check, or the machine.
- A conclusion cost a real round and should not be derived twice.
- A memory entry is due for review, or a claim must be corrected or retired.

## When not to use

- Routine commands and facts the repository already states.
- A plan, an episode, or work in progress: those belong in a task, a scratch note, or a hand-off.
- A conclusion that cannot name the wrong decision it prevents.
- A one-off observation with no reusable claim.

## Before you start

- Run `python tools/tools.py spec` and confirm the optional `memory` tool is enabled. If it is absent, stop; do not create `.agents/memory/` by hand.
- If `.agents/memory/index.md` is absent, run `python tools/tools.py memory index` once.
- Read the index before writing; open only the entries whose names match the work.
- Read `references/entry.md` before authoring a new file or changing an existing one.

## Method

1. Search before deriving. Use the error text, the symptom, or the words you would say when stuck. `memory search` requires a session and records each hit in this session's recall checklist; a search line is a locator, not evidence.
2. Open the full entry, not only its index line or the search snippet. Re-run its evidence; if the evidence no longer reproduces, treat the claim as a hypothesis.
3. Pass the admission gate: name one wrong decision this entry prevents. If you cannot name it, do not write the entry.
4. Write one subject per file. Set `primary_kind` explicitly, list all `kinds` in strict kind order, and choose the primary kind and source honestly; use the primary kind's sections and `evidence_sections` from `tools/memory/kinds/<kind>/README.md`. Secondary kinds are tags only. State one claim that is usable on its own.
5. Verify only by re-running the evidence. `python tools/tools.py memory verify` updates the verified date; reading an entry is not verification.
6. Correct an existing entry in place. Put the refuted belief on a `Former claim:` line, then `python tools/tools.py memory revise` and `python tools/tools.py memory reverify` as appropriate.
7. Record `python tools/tools.py memory use <entry> --decision ... --evidence ...` only when the entry actually changed a decision. A search hit is discovery, not use; `use` also ticks the matching recall line in this session's checklist. A citation is one decision: the same entry may be cited again for a different decision or in a different session, but the same `(entry, session, decision)` is refused as a duplicate.
8. Retire a claim that no longer holds, with a reason; do not delete it. End a review pass with `python tools/tools.py memory index` and `python tools/tools.py memory check`.
9. Before stopping, complete any reusable-claim write or revision and regenerate the index, then run the generated finish view; its `memory check` step lists every pending recall for this session. Open each listed entry in full; if it changed a decision, run `memory use`; if it did not, tick its `[x]` line in `.agents/memory/recalls/<session>.md`. Ticked entries need no further review. Never cite from a search snippet. A citation, tick or index regeneration after the finish view already ran is a later write: rerun `python tools/tools.py finish` before reporting so the final closure gate validates the final tree.
10. If the memory check fails, fix the entry, ledger or generated view through the owning command; do not hand-edit a generated view.

## Done when

- `python tools/tools.py memory check` exits 0 and lists no pending recalls for this session (each recalled entry is either cited or ticked).
- `python tools/tools.py memory index` has regenerated the index and retired view.
- The new entry is verified, or it is explicitly a candidate with a re-runnable next step.
- A corrected entry has one live claim, with the old belief only under `Former claim:`; the primary kind's sections are the whole body.
- A use is recorded only where the entry changed a decision.
- Repeated use has a distinct decision or session; no duplicate citation is appended.
- No recalled entry is left pending without a tick or a citation.

## Failure modes

- The memory tool is absent → stop; do not create the area or write a substitute.
- Evidence cannot be re-run → leave the entry as a candidate; do not call it verified.
- The admission gate has no answer → do not write; use a task, scratch note, or hand-off instead.
- The subject already has an entry → revise in place; do not open a second version.
- Evidence was pasted into a non-evidence section → move it into an `evidence_sections` section; a source check cannot see it elsewhere.
- Search snippet used as evidence → open and read the full entry; the search line only locates it.
- A recalled entry was read but not used → tick its line; do not record a use, and do not leave it pending.
- `memory use` says the entry was already cited → keep the existing citation; it is a historical
  fact and there is no retraction. Cite again only for a different decision or session.
- A secondary kind needs content rules → only `primary_kind` owns sections and validation; secondary kinds are tags.
- A new kind is needed → register it with a `kind.toml`, `adapter.py` and `README.md`; do not add a one-off section to another kind.
- An entry is past its review date → verify it or retire it; do not ignore the review.
- `python tools/tools.py memory check` fails → fix the entry or run the owning index command; do not edit a generated view.

## Example

A check returns an empty list where a missing row and a refused read look identical. Before writing a probe, search the error text; an existing entry already distinguishes the two cases. Re-run its evidence; it still fails for the refused case, so the entry stays current. Read the full entry, use it to change the report from "no rows" to "the table was not readable", then record one use. Before stopping, `memory check` lists any recalled entry not yet cited; read it and either cite it or tick the checklist line.

## Resources

| Resource | Use when |
|---|---|
| `references/entry.md` | Authoring a new entry or correcting an existing one. |
