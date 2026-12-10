# 0006 — tmp is an extensible scratch namespace

- **Status:** Accepted
- **Date:** 2026-12-09
- **Supersedes:** —
- **Superseded by:** —

## Context

The workspace needs a place for disposable work: an agent's temporary bench, downloads,
experiments and tool caches. The old workspace had a single flat `tmp/` with a NOTE and a
generated index, but the new tools are adapter-based: records carry kinds, and new kinds
must not require engine changes. A two-category tmp (`items` + `cache`) would be the same
mistake at a smaller scale.

## Decision

`tmp/` is an extensible scratch namespace with a fixed engine and discovered kinds.

- A kind declares its directory, identity, NOTE/index participation, cleanup granularity and
  commands in `kind.toml`; a module implements scanning, views, checks and handlers.
- `scratch` is the first human/agent kind: `SCR` ID, required NOTE, indexed, discarded one at
  a time. `cache` is the first machine kind: tool key, no NOTE, not indexed, cleaned by tool
  or all.
- The root holds `index.md` and the declared kind directories; entries are flat inside a kind.
- There is no status or state machine: a scratch entry exists or is discarded. `tmp list` is
  the only read surface; `tmp index` generates; `tmp check` validates.
- `tmp/` is visible, gitignored and never backed up. Python bytecode is never written; all
  other caches live under `tmp/cache/<tool>/`.
- No destructive command carries `--dry-run`: the exact target (ID, tool, `--all`) is the
  confirmation, and `tmp list` is the preview.

## Rationale

- Kinds differ in identity, metadata and cleanup, not merely in a label; a directory per kind
  is the filesystem form of the adapter axis.
- Flat within a kind keeps IDs addressable and avoids date/subtype nesting that the ID and
  INDEX already answer.
- No status keeps scratch honest: it is disposable by definition, and work that needs
  continuation belongs in a state task.
- Commands are named for tmp's business (`scratch discard`, `cache clean`), not for engine
  symmetry with state.

## Consequences

- A new kind is one directory with a manifest and module; the engine and the other kinds do
  not change.
- `tmp check` validates the root, every kind's entries and the generated index.
- `tmp/` can be deleted wholesale without losing a tracked fact.

## Revisit when

- A kind needs an identity that is neither a time ID nor a directory key, or a lifecycle
  beyond existence and discard.
