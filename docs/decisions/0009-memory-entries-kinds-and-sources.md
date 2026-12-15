# 0009 — Memory entries use kind and source adapters

- **Status:** Superseded
- **Date:** 2026-12-09
- **Supersedes:** —
- **Superseded by:** 0027

## Context

A memory entry needs two independent classifications: what the claim is (content), and what
proves it (evidence). A fixed enum for either would require engine changes for every new
category or source; a hand-maintained list would drift.

## Decision

An entry is a Markdown file in `.agents/memory/entries/` with eight flat fields:
`kinds`, `status`, `source`, `triggers`, `verified_on`, `verified_by`, `retired_on`,
`retired_reason`.

- `kinds` is a list of registered kind adapters, primary first.
- `source` is a registered source adapter; it owns the Evidence shape.
- The body is four required questions — `Prevents / When / Why / Do` — an optional
  `Former claim`, and a single last `Evidence` line.
- Kind adapters (`kinds/<kind>/kind.toml`, optional `adapter.py`) declare tag, order and
  summary; source adapters (`sources/<source>/source.toml`, optional `adapter.py`) declare
  order, selection prompt, summary and Evidence checks.
- The current kind list, source list and source selection tree are generated:
  `python tools/tools.py spec memory` and `python tools/tools.py memory sources`. No README or ADR maintains a live
  list.
- The built-in source set is five: user, agent, repo, doc, web. A source exists only if it
  has its own re-verification protocol; log/test/issue/paper merge into these; model is not
  evidence; native is an import origin, not a source.
- `doc` and `web` keep a verbatim quote plus locator instead of a full backup.

## Rationale

- Two orthogonal axes cover every entry without multiplying record schemas.
- Generated lists remove the second truth that a hand-maintained source table creates.
- Evidence checks are shape checks; the reviewer still decides whether the evidence holds.

## Consequences

- Adding a kind or source is a new directory; the engine does not change.
- `memory check` validates manifests, entry fields, body shape and Evidence patterns.
- A source without a distinct re-verification protocol is a policy smell, not a feature.

## Revisit when

- A source needs a genuinely different Evidence protocol (for example an image hash or a
  dataset query), or a kind needs its own body shape.
