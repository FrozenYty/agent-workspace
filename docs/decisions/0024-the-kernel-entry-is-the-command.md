# 0024 — The kernel entry is the command

- **Status:** Accepted
- **Date:** 2026-12-14
- **Supersedes:** 0023
- **Superseded by:** —

## Context

ADR 0023 put two root wrappers (`workspace`, `workspace.cmd`) in the checkout so a bare command
would exist. That added root files for a host binding, fixed the name to `workspace` while another
instance may choose another name, and kept a launcher framework around a four-line forwarding
script. The real entry has always been `python tools/tools.py`; the docs, however, used `workspace
...` in many places and generated views printed `workspace ...`, so the short name looked runnable
when it was not.

## Decision

`python tools/tools.py` is the only documented entry and the only command the repository ships.
There are no root wrappers and no `tools/launcher/`. `[repo].command` stays `workspace` as the
**internal identifier** printed in generated views; it is not a command to run. Every command
example in README, AGENTS.md, the docs, tool READMEs and tests uses the kernel path. A user who
wants a short name defines a shell function or alias outside the repository, with the name of
their choice.

## Rationale

- The kernel path works on every platform, after any clone or move, with no installation and no
  PATH change. It is the one entry that cannot be out of sync with the checkout.
- A bare short name needs a host binding (PATH entry, profile function, root wrapper, or installed
  console script). Choosing that binding is a host decision and differs per user; shipping one of
  them in the template hardcodes both the mechanism and the name.
- ADR 0023's root wrappers traded a clean root for a convenience; the owner rejected that trade.
  Keeping `workspace` as an internal identifier preserves the view label without pretending it is
  runnable.
- Gradle and Maven wrappers justify their machinery by pinning and downloading a toolchain; this
  wrapper would only forward to a kernel already in the checkout, so it has no such justification.

## Consequences

- The root returns to the contract, config, docs and tool directories; the root wrappers and their
  test disappear. `tools/launcher/` remains removed.
- Every command example is `python tools/tools.py ...`; generated views still print
  `workspace ...` as the internal identifier, and `docs/reference/host-facts.md` says so.
- `[repo].command` becomes the identifier a specialization may rename; it is not installed or
  resolved by any launcher.
- The roadmap's Not planned list states that no launcher or global short command is provided.

## Revisit when

- the workspace stops being checkout-run and a package or console script is acceptable;
- a real installed command is needed by more than one host and a launcher has a concrete benefit
  that outweighs the root or PATH cost.
