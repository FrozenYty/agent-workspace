# 0012 — Config is host-first and tools own their settings

- **Status:** Accepted
- **Date:** 2026-12-09
- **Supersedes:** —
- **Superseded by:** —

> Amended by later settings: `[tools.state]` carries `history_days` and `handoff_review_days`, and
> `[tools.update]` carries `source`; `tmp` and required `handbook` still have no tunable table. The
> rule that a table appears only for a real setting is unchanged.

## Context

The first config put `[host]` after repository and capability sections, and split optional
tool state across `[features]` and tool-named top-level tables. That made the specialization
surface read inside-out and gave one tool two homes. TOML ordering is not semantic, but this
file is the human interface a specialization edits first.

## Decision

`config.toml` describes one workspace instance in this order:

1. `[host]` — the host binding: name, session environment.
2. `[repo]` — the command this checkout installs.
3. `[ids]` — identifier length and prefix registry.
4. `[tools.<name>]` — whether a workspace tool is enabled and how it is configured.

Rules:

- There is no `[features]` table.
- An optional tool manifest declares `optional = true`; the kernel skips it unless
  `[tools.<name>].enabled` is true.
- A tool's enablement and its settings live in the same table:
  `[tools.memory] enabled / review_days / max_entry_bytes`.
- A tool with no globally tunable parameter has no `[tools.<name>]` entry. `state` and `tmp`
  currently have none; the absence is deliberate, not an omission.
- `agent-knowledge` and `agent-papers` are sibling systems with their own config; they never
  appear here.
- `[ids].prefix_length` and grouped `[ids.prefixes.<tool>]` stay global because identifiers cross tools.

## Rationale

- Host is the first fact a specialization changes; putting it first matches the act.
- Enablement belongs to the tool it enables; a separate `[features]` is a second truth.
- Tool settings are namespaced by tool, so adding a tool cannot collide with a top-level key.
- No empty placeholder tables: a tool appears when it has a real setting.

## Consequences

- Kernel gating reads `optional` from the tool manifest and `enabled` from the tool's config
  table.
- Memory reads `[tools.memory]`; its README and ADRs use that path.
- `python tools/tools.py spec` remains the machine-readable interface; comments in config do not enumerate
  generated facts.

## Revisit when

- A capability is not owned by a tool and needs a global switch, or a tool needs a scope that
  is not per-instance.
