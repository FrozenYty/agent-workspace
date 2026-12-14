# 0001 — Docs are routers; exhaustiveness is generated

- **Status:** Accepted
- **Date:** 2026-12-09
- **Supersedes:** —
- **Superseded by:** —

## Context

A document that restates what the code already knows becomes wrong as the code changes. The
previous workspace paid for this repeatedly: field lists, command lists and rules copied into
prose drifted from the mechanism they described.

## Decision

A README or policy page holds only facts that require a design decision to change. Everything
exhaustive — fields, commands, events, invariants — is generated from the mechanism and printed
by `python tools/tools.py spec`, or reported by `python tools/tools.py check`. Documents link to those outputs; they do
not copy them.

Kind-specific policy lives beside the kind, in `tools/state/kinds/<kind>/README.md`; core
documents route to it instead of enumerating kinds.

## Rationale

- A copy is correct only until the next change; a link is correct as long as the mechanism is.
- The reader who needs an exhaustive answer is already running the tool.
- Kind policy beside the kind keeps the rule and its mechanism in one place.

## Consequences

- Adding a kind, command or rule does not require editing a core README.
- `python tools/tools.py spec` must expose enough for a reader to work without prose copies.
- Review enforces the rule; a copied list is a defect even when it is currently correct.

## Revisit when

- A reader without tool access must be served, or the generated spec becomes harder to read
  than the prose it replaced.
