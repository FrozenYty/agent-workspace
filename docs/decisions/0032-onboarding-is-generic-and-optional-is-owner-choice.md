# 0032 — Onboarding is generic and optional is the owner's choice

- **Status:** Accepted
- **Date:** 2026-12-16
- **Supersedes:** —
- **Superseded by:** —

> Amended by [ADR 0043](0043-handbook-is-required-and-its-routes-are-read-before-work.md):
> handbook is required and no longer belongs to the optional set; this owner-choice policy
> continues to govern the remaining optional tools (identity and memory). A checkout with an
> owner-authored `.agents/handbook/` area is also specialized for the setup-state heuristic.

> Amended by [ADR 0053](0053-roles-hold-tenure-events.md): identity no longer registers the state
> succession protocol, so disabling it removes only its own commands and startup row while its
> area and records remain on disk. The generic owner-choice policy is unchanged.

## Context

The workspace needs a first-use path that a new owner can run through an AI assistant without
reading the repository first. The owner rejected a setup skill and a translated README. Earlier
drafts made optional tools depend on assistant-side criteria ("enable it when the workspace has a
real use") and wrote each tool's steps into the onboarding narrative. That violated two rules: an
optional tool is enabled only by the owner's choice, and a new tool should not force a rewrite of
the front door.

A repository audit also found that the earlier setup assumptions were not true:

- the smoke test created synthetic state records to prove the session; all default
  `requires_session` commands mutate, while `host check` already prints a read-only `session.id`
  row;
- "roll back to the template" was incorrect: disabling identity removes the state `succession`
  protocol, so surviving `SUC…` records fail state checks; identity's area is created by its
  commands, not by a config edit; disabling never deletes authored data;
- `spec` lists only enabled tools, so it cannot enumerate optional choices;
- optional enablement, folds and checks were duplicated across README, architecture, host facts,
  roles where it should be owner-local;
- a naive heading check would be fooled by fenced Markdown examples in the identity and memory
  owner READMEs.

The decision follows several stable design observations: explicit, informed, revocable choice is
the basis for offering optional capabilities; defaults shape behaviour, so owner choice must be
explicit and default-off; informed choice means effects before action, easy dismissal and global
controls; a single consolidated pass avoids confirmation fatigue; and progressive disclosure lets
generic orchestration load only the owner README section it needs. Reference material stays
neutral and map-like, while how-to pages contain action. No external source prescribes the exact
section names below; the names are a local synthesis of those principles.

## Decision

- **One policy home.** [optional-tools.md](../reference/optional-tools.md) owns optional meaning,
  owner choice, the offer/reply rules, discovery, the switch, data/disable semantics and the
  `## Enablement` contract. README, start, specialize, roles, AGENTS, host facts and every
  optional owner README link to it instead of restating the policy.
- **Maps, manuals, orchestration.**
  - The `## Tools` tables in README, architecture and roles are the map; `ARCH-1` checks
    membership, canonical order and required/optional claims. `AGENTS.md` keeps a hand-maintained
    area map; an `area` manifest field remains a future decision.
  - Each tool's owner `README.md` is the manual for its effects, enablement, verification and
    disabling.
  - `README` prose, `start.md`, `specialize.md` and `host-facts.md` are generic orchestration;
    they do not list current optional tools, their counts, or their enablement steps. A new
    optional tool adds its manifest, owner README and map rows; it does not rewrite onboarding
    narrative.
- **The owner chooses; setup never infers.** All optional tools are off by default and offered
  once per setup in canonical order, one at a time, after an itemized list with neutral effects.
  Only an explicit yes enables a tool. `no`/`later` continue with the tool off and are not
  re-asked; `default`/`you decide` leave undecided tools off and stop (earlier explicit yeses
  stand); `all off` cancels all; `enable all` is accepted only after itemization and read-back;
  `stop`/`cancel` applies nothing; a request for advice gets effects/tradeoffs only, not a
  recommendation, a choice, or consent. Choices are deferred until the pass ends; setup writes no
  ledger and is not auto-presented in later sessions. A reconfiguration changes only what the
  owner asks for.
- **Setup state is read from the tree.** A checkout is unspecialized only while it matches the
  template defaults and has no optional tool enabled or area; there is no setup ledger. A
  specialized checkout is reconfigured only as requested. If an owner keeps every default, the
  state is indistinguishable from a fresh template and an explicit setup request may offer the
  options again; setup is never automatic.
- **The `## Enablement` contract.** Each optional owner README has exactly one H2
  `## Enablement`, outside code fences, with H3s `Effects`, `Enable`, `Verify`,
  `Disable and roll back`, and optional last `When disabled`; H4 details are allowed, other H3s
  are not. `ARCH-4` checks the structure, non-empty sections, paired config blocks
  (`[tools.<name>]` with `enabled = true/false`), the Markdown policy link, optional top-level
  tools only, and that non-optional tools do not declare `## Enablement`. `ARCH-4` skips fenced
  code and does not regex prose. Effects state concrete before/after
  changes, cross-tool registrations, what starts empty, data retention and limits; Verify requires
  observable results, not command success.
- **Identity follows the owner's intent, not an existing persona.** Enabling identity registers
  the state `succession` protocol, adds commands, and creates no persona or lease; no existing
  persona is required. A session is anonymous until it assumes a persona. Persona creation or
  assumption uses `identity-lifecycle` only when the owner asks; no fake persona or lease is
  created. Enabling requires `state fold` and `identity fold`; `Verify` includes both checks and
  the read-only `host check` session row when needed.
- **Disabling is not rollback or deletion.** Owner READMEs own exact `Disable and roll back`
  steps. Disabling removes commands and protocol registration; it never deletes authored data or
  areas. Identity with surviving `SUC…` records must not be raw-disabled; keep it enabled or make
  a deliberate data/protocol decision. There is no generic "roll back to the template" promise.
- **Read-only setup verification.** Setup does not create a task, handoff, persona, lease, page,
  memory entry, use, recall or test record. Verification reads `host check` (the `session.id`
  row), `spec`, `state read`, enabled-tool Verify commands and aggregate `check`; an empty state
  is valid. Empty generated areas/views produced by documented enable commands are allowed.
- **Scope.** No setup skill, no README.zh, no generated tool maps, no e2e in this decision; the
  reference behavior suite and scripted dry runs validate the change. A new optional tool must
  also add tests when a branch can fail. ADR 0031's ordering rule is unchanged; this decision
  extends its new-tool workflow with `## Enablement`, the policy, and the area map row.

## Rationale

- Owner-chosen optionality is a property of the workspace's autonomy, not a recommendation the
  assistant should optimize. A fixed offer pass with explicit answers makes the boundary
  auditable and avoids both silent enabling and repeated nagging.
- Keeping policy once and tool facts in the owner README makes each fact local to its owner; the
  generic setup reads the map and the relevant section instead of carrying a copy of every tool.
- A structured Enablement contract gives the assistant exactly the four facts it needs (effects,
  action, proof, off/rollback) without turning prose quality into a brittle check.
- Correcting rollback, identity and read-only verification removes false promises that would
  have failed on a real specialization.

## Consequences

- `docs/reference/optional-tools.md` and `docs/how-to/start.md` are new; README, roles, specialize,
  host-facts and AGENTS become generic and link them.
- Optional owner READMEs gain/rewrite `## Enablement`; `ARCH-4` and its tests are added. Identity's
  zero-persona state and handbook optional gating gain behavior coverage.
- `ARCH-1` validates the required/optional claims in README and roles; `required (foundation)` is
  the preferred label.
- Stale claims about area creation, disabling, `spec` optionality, `repo.command`, and optional
  counts are corrected.
- Adding an optional tool: manifest, owner README with Enablement, three map rows, config rows if
  any, AGENTS area row if any, tests when needed. Required/foundation tools add map rows but no
  Enablement; a foundation tool also declares `base_order`.
- `AGENTS.md` area rows, owner README prose, and area/role descriptions remain reviewed rather
  than machine-proved. `spec` shows enabled tools only; the map is the discovery surface.

## Revisit when

- optional tools need a machine-readable discovery/offer schema (then read it from a manifest,
  not parsed README prose);
- `area` metadata is added to make the AGENTS table and Area claims machine-checkable;
- the owner wants generated tool maps or a setup skill;
- the five-slot Enablement contract proves insufficient for a tool whose lifecycle needs more
  than Effects, Enable, Verify, Disable and roll back;
- localization of the README is reconsidered.
