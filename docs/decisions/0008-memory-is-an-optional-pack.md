# 0008 — Memory is an optional pack

- **Status:** Accepted
- **Date:** 2026-12-09
- **Supersedes:** —
- **Superseded by:** —

## Context

Every host now offers a different memory: DSH has none, Claude Code has machine-local
project memory, Codex has local memories that are off by default. A workspace memory cannot
depend on any of them, and it should not silently mirror a private store.

## Decision

Memory is an optional tool and an optional area.

- `[tools.memory].enabled = false` by default; the kernel does not discover the tool when false.
- When enabled, `.agents/memory/` is required; `memory index` creates the generated views and
  the citation ledger.
- Two tiers coexist: native host memory is automatic, private and machine-local; workspace
  memory is hand-written, evidence-backed, reviewable and portable.
- There is no automatic sync and no import command in this repository. A specialization may
  import a native memory, but it must map the claim back to its original source
  (user / agent / repo / doc / web); `native` is not a source.
- Sizing and review live in `[tools.memory]` config, not in code.

## Rationale

- DSH has no memory; a required memory would make the workspace host-dependent.
- Claude/Codex memories are local and private; copying them would create a second truth.
- Optionality lets a specialization choose: native only, workspace only, or both with a
  documented boundary.

## Consequences

- `python tools/tools.py check` skips memory when disabled.
- The public mold ships disabled; a specialized instance enables it and creates its own entries.
- Root AGENTS/docs must say when memory is enabled rather than assuming it.

## Revisit when

- A host exposes a portable, evidence-preserving memory that can be read without copying.
