# 0031 — Tool order derives from base order and names

- **Status:** Accepted
- **Date:** 2026-12-15
- **Supersedes:** —
- **Superseded by:** —

> Amended by [ADR 0043](0043-handbook-is-required-and-its-routes-are-read-before-work.md):
> handbook is now required, so the canonical order is `host`, `check`, `handbook`, `state`, `tmp`,
> `update`, `identity`, `memory`. The derivation rule is unchanged.

## Context

The workspace has a canonical tool order: `host`, `check`, `state`, `tmp`, `handbook`,
`identity`, `memory`. The owner wants this order to remain a strict, universal norm while new
tools insert automatically: `host` and `check` are foundation tools; other required tools and
optional tools are ordered alphabetically by name.

The previous implementation derived the required/optional groups from `optional` and names, but
hardcoded the foundation pair in `TOOL_BASE = ("host", "check")`. That made the foundation set a
code special case: a new foundation tool required a kernel change, and `--help`/`spec` and the
documented tables could only agree by repeating the hardcoded knowledge. Giving every tool a
numeric `order` was rejected because it would make every new tool choose a manual position and
break alphabetical insertion.

The owner also asked for anti-drift checks: tool order appears in three documented tables, in
`config.toml`, and in the filesystem itself, so a change must not silently leave one surface
stale.

## Decision

- **Order is derived from manifests and names.**
  1. Foundation tools declare `base_order`, a unique positive integer; they come first, ascending by
     `base_order`.
  2. Other required tools (`optional` absent or false, no `base_order`) follow alphabetically by
     name.
  3. Optional tools (`optional = true`) follow alphabetically by name.
  - `optional` controls enablement only; it is not a sort field. Ordinary tools never declare
    `base_order`, so new required/optional tools insert automatically by name. A new foundation
    tool declares `base_order` and needs no kernel, helper or check code change.
  - Foundation tools currently declare `base_order = 10` (`host`) and `20` (`check`); the gaps keep
    room for later foundation additions. `base_order` is additive metadata; the tool manifest
    `schema` remains 1.
- **One order source.** `lib.canonical_tool_order(metadata)` is shared by the kernel and the
  architecture check. The kernel validates `base_order` (positive integer, unique, required tools
  only), sorts discovered tools through the helper, and therefore `spec` and `--help` inherit the
  order. `TOOL_BASE` is removed.
- **Anti-drift checks.** Three `ARCH` rules cover the machine-checkable surfaces:
  - `ARCH-1`: the `## Tools` tables in `docs/reference/architecture.md`, `README.md` and
    `docs/reference/roles.md` match the manifest tool set in canonical order; where a `Required?`
    column exists, it agrees with `optional`.
  - `ARCH-2`: every `tools/<name>/` tool has an owner `README.md`.
  - `ARCH-3`: `config.toml` `[tools.<name>]` tables and `[ids.prefixes]` groups name only known
    tools and preserve their relative canonical order.
- **Authored docs stay authored.** README and roles tables remain authored views validated against
  manifests; they are not generated. Names, order, required/optional claims, owner-doc existence
  and config order are machine-checked; area descriptions, role prose and implementation notes
  remain review responsibilities. The `AGENTS.md` area table is still reviewed prose because tool
  manifests do not declare an area field; adding area metadata is a separate future decision.
- **New tool workflow.** Add `tools/<name>/tool.toml` (with `optional`; `base_order` only for a
  foundation), its entry module and `README.md`; the kernel, `spec` and `--help` include it in
  order automatically. Add its row to the three `## Tools` tables and, if it has settings or ID
  prefixes, place them in canonical order in `config.toml`. `ARCH-1`/`ARCH-2`/`ARCH-3` fail until
  the documented and config surfaces agree.

## Rationale

- Alphabetical insertion inside the required and optional groups means a new ordinary tool needs no
  ordering decision and cannot be inserted "in the wrong slot".
- Foundation tools are different by nature; declaring their order once in their manifests keeps
  the fact local to the tool, removes the hardcoded pair from code, and lets a future foundation
  be added without a kernel change.
- The checked surfaces are exactly the facts that can be derived mechanically (membership, order,
  required/optional, owner file, config order). Keeping prose authored avoids turning README and
  roles into generated catalogs while still making silent drift fail the gate.
- Checks follow the repository's ownership boundary: order is a repository-wide contract, so it
  belongs in `tools/check/checks/architecture.py`, not in one tool's `check(ctx)`.

## Consequences

- `tools/host/tool.toml` and `tools/check/tool.toml` gain `base_order`; `TOOL_BASE` disappears from
  `tools/lib.py`. `lib.canonical_tool_order` takes `(base_order, optional)` metadata.
- Existing ordinary tools keep their manifest shape; custom tools without `base_order` remain
  ordinary required/optional tools. A tool declaring `base_order` must be required and must use a
  unique positive integer.
- `spec` and `--help` show canonical order; `README`, `architecture` and `roles` tables are
  validated for order and required/optional claims; every tool has an enforced owner README;
  `config.toml` tool/prefix order is enforced.
- New tools require manifest + owner README + three table rows (+ config rows if applicable); no
  kernel or check code change. Foundation additions require only `base_order` + docs.
- `AGENTS.md` area rows and prose descriptions remain reviewed; changing tool areas still needs
  manual edits.
- ADR 0007's view-order rule and ADR 0003's adapter-order pattern remain the precedent; this
  decision only fixes tool ordering and its checks. ADR 0028's manifest-order pattern for kinds and
  sources is the same idea at the adapter layer.

## Revisit when

- required or optional tools need a non-alphabetical order (then an explicit order field may be
  justified, with the same derived-and-checked contract);
- foundation tools become numerous enough that `base_order` values need a separate registry;
- the owner wants generated tool tables or an `area` field to machine-check `AGENTS.md`;
- a tool needs to be documented or configured in a new order surface that the checks do not cover.
