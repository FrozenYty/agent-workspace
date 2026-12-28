# 0033 — E2E is a deterministic instance relay

- **Status:** Accepted
- **Date:** 2026-12-16
- **Supersedes:** —
- **Superseded by:** —

> Fixture amended by [ADR 0043](0043-handbook-is-required-and-its-routes-are-read-before-work.md):
> handbook is required baseline and the relay enables only identity and memory as optional tools.

> Fixture amended by [ADR 0053](0053-roles-hold-tenure-events.md): the relay offers a role against
> a written handoff and accepts it with a synthesis; state has no succession protocol.

## Context

The reference suite has unit tests, integration tests, and optional-combination workflows, all
driven through the public CLI in temporary copies. The roadmap's next item was the first
end-to-end test: "a real instance and one complete workflow." There was no test that started from
an unspecialized template, specialized a full instance, carried one task across two sessions, and
left the tree verified.

The workspace distinguishes three different kinds of evidence:

- integration tests own one tool, one rule, or one error branch;
- manual/pre-recorded skill evaluations own model and harness behavior
  ([evaluate-a-skill.md](../how-to/evaluate-a-skill.md)); they are not CI gates;
- an e2e test must prove the assembled instance works as a whole without adding a model,
  network, live workspace write, or test-only production path.

CI needs a deterministic test. A model-dependent run would be slow, nondeterministic, and
environment-specific, and cannot cover every job in the CI matrix.

## Decision

- **E2E is a deterministic, whole-instance journey.** Tests live under `tests/e2e/` and run in
  CI. They use a temporary copy, the public `tools/tools.py` CLI, authoritative record files and
  the documented folds/checks. They do not call a model or harness, use the network, sleep, or
  touch the real workspace.
- **The first e2e is one full-instance relay.** The fixture explicitly enables all optional tools
  to exercise the whole stack; this is a test choice, not the default or a recommendation. It
  specializes a fresh copy through the manual path with a custom `session_env`, follows each
  owner README's `## Enablement` steps, and verifies the resulting instance.
- **One task crosses two sessions.** Session A creates and claims a task, authors a handbook
  policy page, writes and verifies a memory entry, searches and uses it, assumes a persona,
  offers a succession and releases the lease, then writes a pending handoff. Session B reads the
  state and handoff, claims the handoff, accepts the succession and assumes the persona, adopts
  the task, searches/uses the memory entry, and finishes the task with the check evidence. Both
  sessions fold/index and run checks; the final assertions cover state, handoff, identity,
  memory uses/recalls, handbook routes, sessions, `spec`, and the green `check`.
- **One test, one continuous journey.** The first scenario is a single test so the cross-session
  continuity is not split into independent fixtures. It is marked `slow` but never skipped or
  xfailed; CI runs it.
- **Scope boundaries stay explicit.** The first e2e does not enumerate task events, error branches,
  failure recovery, `tmp/`, the second host, or a model/harness run. Integration tests own those
  branches; real agent/harness behavior is a separate manual/recorded evaluation; the second host
  is its own roadmap item.
- **Test hygiene.** Assertions use returned IDs, frontmatter facts, exact observable views and
  check exit codes; no exact timestamps, whole-file snapshots or sleeps. Authored records are
  written as a user/agent would write them; test helpers copy the workspace and fill scaffolds,
  but do not bypass the CLI under test. No production command or fixture is added for e2e.
- **Documentation follows the test.** `tests/README.md` gains the e2e rules and scenario boundary;
  `docs/roadmap.md` moves the first e2e out of Next and keeps the second host there. The earlier
  Track 2 decision (ADR 0032) is unchanged; it only deferred e2e to this decision.

## Rationale

- The missing evidence was not another command test; it was continuity across a session boundary
  in a fully enabled instance. One journey with state, identity, memory and handbook exercises
  the interactions that per-tool tests cannot prove together.
- Keeping the test deterministic and model-free lets every CI job run it and keeps failures
  attributable to the workspace rather than a model. Model behavior already has a separate,
  recorded evaluation method.
- Enabling all optional tools in the fixture is the only way to exercise the full stack in one
  instance; the owner-choice policy still governs the template default and every real setup.

## Consequences

- `tests/e2e/` now exists with one scenario; `tests/README.md` and the roadmap reflect the new
  level and boundary.
- Optional tools are all exercised in one real sequence: their Enablement steps, generated views,
  cross-tool registrations and final checks must agree.
- Identity succession, task adoption and handoff claiming are now tested together; a regression
  in how those protocols interact can fail this test even when each integration test passes.
- Adding an optional tool or changing the enabled set may require extending the fixture and the
  exact `spec` assertion; per-tool behavior still belongs in integration tests. Adding a second
  host may create a second e2e or a parameterized scenario; that is a later decision.
- No new production code, marker family, fixture command or CI job is introduced. The test is one
  additional `slow`-marked pytest case; CI remains the existing six-job matrix.
- A live DSH/agent acceptance remains a separate, recorded evaluation, not a CI gate.

## Revisit when

- a second host exists and its onboarding/workflow differs enough to need another e2e scenario;
- the e2e becomes slow or flaky enough to justify splitting or moving it out of the default CI
  matrix;
- an optional tool adds a lifecycle surface the current journey cannot meaningfully exercise;
- live harness/model acceptance becomes reproducible and cheap enough to automate outside the
  deterministic suite.
