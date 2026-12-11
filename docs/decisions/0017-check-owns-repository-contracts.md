# 0017 — Tool checks and repository contracts have separate owners

- **Status:** Accepted
- **Date:** 2026-12-11
- **Supersedes:** —
- **Superseded by:** —

## Context

The aggregate check started as one file that held both tool-specific checks and repository-wide
contracts. As tools and skills grew, that file became the place where every new rule was added,
even when a tool already owned the area. A single failing tool check could also abort the whole
run and hide later checks, so a green result was less trustworthy than it looked.

## Decision

- A tool owns the checks of its own area and may export `check(ctx) -> list[str]`.
- The check tool aggregates tools through `Context.check_all()`. A tool failure becomes a
  reported `CHECK-1` (WorkspaceError) or `CHECK-2` (unexpected failure); it does not abort the
  remaining checks.
- Repository-level contracts that no single tool owns live under `tools/check/checks/`: docs,
  cache, STM declarations and skill packages.
- `check.py` is an orchestrator. It does not contain a tool's domain rule or a repository
  contract's implementation.
- Checks are read-only and return problems, not prose. They do not import another tool's
  internals.

## Rationale

Ownership follows knowledge: the tool that owns an area is the only place that knows its invariants.
Separating repository contracts keeps the aggregator from becoming a second tool, and isolating
failures makes one broken check visible without hiding the rest. The split also gives a new rule one
obvious home: tool check or repository check.

## Consequences

A new tool check is added to the tool, not to `check.py`. A new repository contract is added under
`checks/`, not to a tool. The check output names the failing tool or contract, and a broken check
cannot silently suppress later evidence.

## Revisit when

Revisit when checks must run remotely, when an optional check provider becomes a real deployment
need, or when a repository contract becomes owned by a single tool after all.
