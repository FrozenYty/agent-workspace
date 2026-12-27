# 0043 — Handbook is required and its routes are read before work

- **Status:** Accepted
- **Date:** 2026-12-26
- **Supersedes:** 0019 (optional-tool status)
- **Superseded by:** —

> Amended by [ADR 0049](0049-explicit-startup-order.md): the Start-step and `ROUTE-3` mechanics
> below are replaced by explicit startup order and the generated `startup` view. Routes are read
> through the `handbook routes` startup step (order 20); AGENTS keeps a fixed three-step boot
> that runs `python tools/tools.py startup` and follows each step's owner README; `ROUTE-3`
> checks that the generated startup steps include `handbook routes`. The required-read and
> owner-authored handbook rules stand; only the historical AGENTS route-step mechanics are
> amended.

## Context

ADR 0019 introduced handbook as an optional, self-registering home for user-owned local facts,
policies and files; ADR 0026 paired its `handbook-page` protocol with an STM; ADR 0032 placed
handbook in the owner-choice optional set. In practice a real workspace enabled it from the start:
its environment, collaboration and git pages govern ordinary work, and they are the only durable
home for facts that are not current task truth, repository design, evidence-backed memory or
disposable scratch.

Optionality left the class of local facts without a guaranteed home. More importantly, a page's
`when` trigger only works if an active registry exists and an agent reads it. `AGENTS.md` required
`state read` at start but never required reading handbook routes; even an enabled handbook could
sit invisible. Meanwhile the optional offer could not name or recommend it, so an owner who chose
the default could run without any local-fact store.

The owner decided the shape: handbook becomes required, its empty state stays legal and its
content stays owner-authored, identity and memory remain optional, and the session contract gains
a required routes read step. This follows state's quality bar for the design — an always-present
surface, explicit states and empty state, generated views, checks, tests and an ADR — without
turning the small page lifecycle into a second state system.

## Decision

1. **Required tool, not an optional capability.** `tools/handbook/tool.toml` has no `optional`
   flag. The kernel always discovers its commands, protocol and check; there is no
   `[tools.handbook].enabled`, no `## Enablement` section and no place in the optional setup
   offers. In the canonical derived order it sits with the other required tools:
   `host, check, handbook, state, tmp, update`, followed by optional `identity, memory`.
   `[ids.prefixes]` follows the same order where a prefix exists.
2. **Empty is valid; content is owner-authored.** The template ships no `.agents/handbook/` area,
   no sample page and no generated empty views. An absent area or a zero-page handbook is valid:
   `handbook list` prints `routes: 0`, `handbook check` and aggregate `check` pass. `handbook
   index` creates the area and empty views; `handbook new` creates the first page. Setup, update
   and checks never author a page, and enabling is not a concept for this tool.
3. **Read routes before acting.** `AGENTS.md` Start gains a required step after `state read`:
   read `.agents/handbook/routes.md` when it exists, then open only the active pages whose `when`
   applies to the work about to be done. An absent or empty routes file means no local policy is
   registered. Routes are a generated view: read them, never hand-edit them. `ROUTE-3` fails
   `check` if Start stops reading the handbook routes as a required numbered step before acting.
4. **Owner-owned durable facts, not scratch.** Handbook holds current local facts, policies and
   reference files. State holds current work truth; `tmp/scratch` holds disposable scratch,
   downloads and experiments; `tmp/cache/<tool>/` holds regenerable tool output; docs hold
   repository design; memory holds evidence-backed reviewed claims. Scratch is promoted only by
   deliberately authoring or updating a handbook page, never by copying the scratch directory.
5. **Checks and migration.** Handbook's existing check runs unconditionally as part of aggregate
   `check`; an absent area contributes no problems. `ARCH-3` rejects an `enabled` key under a
   required tool so the retired switch cannot silently return. Existing pages, files and
   generated views remain instance-owned and are preserved. The ownership guide and setup
   procedures record the migration; identity and memory keep the ADR 0032 owner-choice policy.
   Tests cover the required surface, empty state, read contract, retired switch, normalized
   fixture, optional combinations and the full e2e relay.

## Rationale

- A class of durable facts that every real workspace has needs one guaranteed home. Making
  handbook optional did not keep the template neutral; it made local facts more likely to leak
  into state, docs or memory, or to be lost.
- "Required" is about capability, not consent to content. A required tool that can be legitimately
  empty preserves owner authorship and avoids setup creating fake pages; it matches `tmp`, whose
  area is valid when missing.
- Triggered local policy is only operative when the trigger registry is guaranteed to exist and
  an agent is required to read it. The Start step is therefore part of the decision, not a
  documentation afterthought, and `ROUTE-3` keeps that step from silently disappearing.
- The handbook lifecycle is intentionally smaller than state's multi-protocol current-work truth:
  one owner-authored page lifecycle with archive/restore, no events, review clock or automatic
  expiry. Aligning with state's quality means making this small surface explicit, checked and
  migrated deliberately, not copying state's machinery.
- Identity and memory answer different questions — a chosen persona and evidence-backed reusable
  claims — so they remain owner-choice optional capabilities. Handbook is the baseline shelf;
  the owner still decides which books exist.

## Consequences

- README, architecture, roles, concepts, host-facts, tool-design, docs router, start/specialize,
  update guide, tools/tmp boundary and tests reflect the new required order and no longer offer
  handbook as an optional switch. `tools/README.md` keeps the generic optional contract for
  identity and memory.
- `config.toml` loses `[tools.handbook]` and orders `[ids.prefixes.handbook]` before state, tmp
  and identity. Existing specializations remove the legacy block, keep their pages, regenerate
  views if needed and run `check`; their pages do not move and no template page is copied over
  them.
- Aggregate `check` now always runs handbook's check. A missing generated view in an existing
  area fails until `handbook index` runs; an absent area and a zero-page indexed handbook both
  pass.
- Setup no longer asks about handbook and never creates a page for verification. The e2e fixture
  enables only identity and memory while exercising handbook as required baseline. The normalized
  reference fixture clears handbook records and any legacy enablement block, like state entries.
- ADR 0032's owner-choice policy continues for the remaining optional tools; its handbook
  membership is narrowed by this decision. ADR 0033's e2e journey and ADR 0036's normalization
  gain the corresponding fixture changes.

## Revisit when

- Owner-authored local facts need a lifecycle beyond active/archived, or more than one page kind;
- a second required area needs the same "empty is valid" contract and the shared rule should move
  to a reference page;
- handbook becomes large enough that routes or catalog need another read surface or paging;
- a required tool other than handbook has owner-authored content and the required-versus-optional
  boundary needs restating;
- the harness offers a built-in local policy mechanism that could replace the routes read step
  without weakening the owner-owned content and audit trail.
