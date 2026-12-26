# 0036 — Pytest runs on a normalized reference copy

- **Status:** Accepted
- **Date:** 2026-12-16
- **Supersedes:** —
- **Superseded by:** —

> Fixture amended by [ADR 0043](0043-handbook-is-required-and-its-routes-are-read-before-work.md):
> normalization also removes the owner-authored handbook area and any legacy handbook enablement
> block; the remaining optional tools are identity and memory.
>
> Execution amended by [ADR 0045](0045-inject-the-workspace-root-and-run-tests-in-process.md):
> tools run in-process against the normalized copy by default; real subprocesses cover only the
> entry/process contract; the fixture keeps `tests/` (docs link into it) and skips `.github/`.
> The normalized-copy and normalization rules remain in force.

## Context

The reference behavior suite copied the checkout into a temporary directory. On the template that
copy has template defaults: optional tools disabled, empty state and session registry, generic host
name, and `WORKSPACE_SESSION_ID`. A configured workspace does not: it enables optional tools, has
records and state entries, may have session rows, and binds a different session environment.

Running pytest in a specialized workspace failed tests that were asserting the difference between
that instance and template defaults, not the CLI's behavior. The suite documentation therefore
said pytest belonged to a pristine reference tree and directed configured workspaces to `check`
alone. A workspace that changed reference code could not run the behavior suite.

## Decision

- The template fixture copies the checkout to a temporary directory, then resets instance-owned
  configuration and data in the copy to template defaults:
  - `[host].name = "generic"`, `[host].session_env = "WORKSPACE_SESSION_ID"`, and
    `[repo].command = "workspace"`;
  - optional tools disabled and their `.agents/<tool>` areas removed;
  - state entries cleared and the generated state views folded; session registry rows cleared.
- Tools, tests, docs and skills remain as checked out. Tests therefore cover the checkout's
  reference code, docs and methods, not the instance's configuration or records.
- The fixture never writes to the real workspace. Normalization lives in
  [tests/support.py](../../tests/support.py); no production command or test-only path is added.
- `check` remains the gate for the current instance; `pytest` is the reference behavior gate. A
  configured workspace can run both.

## Rationale

- The behavior suite asserts template-default conditions. Resetting the copy makes those
  conditions explicit and reproducible instead of coupling tests to one instance.
- The workspace already separates `check` (instance contracts) from pytest (reference behavior);
  normalizing the temporary copy lets both run everywhere.
- Optional tools are derived from their manifests, and only instance-owned files are reset, so
  the fixture does not duplicate template content or maintain an optional-tool list.

## Consequences

- Local specialized checkouts can run pytest; the full suite passes on a specialized workspace.
- A pytest failure points at reference tools, tests, docs, skills, or the fixture, not at the
  instance's configuration or records; a `check` failure covers those.
- The fixture reads tool manifests, rewrites a few config keys, removes optional areas, clears
  state and session rows, and invokes `state fold` only when state entries existed.
- Normalization is a deterministic baseline, not a statement that optional tools are untested:
  tool suites enable their optional tool explicitly, optional-combination tests cover enabled
  sets, and the e2e relay enables every optional tool; gating tests cover the disabled default.
- A user who rewrote docs or skills must keep them compatible with the reference tests; the
  fixture does not restore template docs or skills.
- [tests/README.md](../../tests/README.md) owns the test recipe; this ADR owns the reason.

## Revisit when

- tests need to exercise an instance-specific configuration as the subject; add a distinct fixture
  or scenario instead of weakening normalization;
- every test becomes configuration-agnostic; or
- an optional tool owns an area not named after the tool.
