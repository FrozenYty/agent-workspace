# 0003 — A fixed engine and discovered kinds

- **Status:** Accepted
- **Date:** 2026-12-09
- **Supersedes:** —
- **Superseded by:** —

## Context

Record kinds will grow beyond tasks and handoffs. An engine that names its kinds must be edited
for every addition, and every edit is a chance to break the kinds it already serves.

## Decision

The state engine is fixed: read, fold, check, sessions. Kinds are directories under
`tools/state/kinds/<kind>/`, discovered from `kind.toml` and a module that implements load, view,
problems, and handlers. The manifest declares fields, view sections, commands, events and
dependencies; the engine validates the declaration and merges contributions.

Kinds do not import each other. Cross-kind behavior travels as events declared in the manifests
(`task.claimed`, `task.void`, …), and each kind applies the events it subscribes to. A kind owns
its view selection: the engine merges sections, it does not decide what is latest or what
matters.

## Rationale

- The engine is the stable part; kinds are the part that grows.
- Events keep kinds independent without coupling their code.
- View selection is domain judgment and belongs to the domain, not to the engine.

## Consequences

- Adding a kind is a directory, a manifest, a module and a prefix; the engine is unchanged.
- The manifest schema is versioned and accepted only in the form the engine reports.
- A missed handler, duplicate command or closed-world event is a load-time failure.

## Revisit when

- Discovery or event routing becomes a measurable cost, or a new kind cannot be expressed
  without changing the engine.
