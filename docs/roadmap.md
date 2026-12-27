# Roadmap

What is not done yet, in the order it matters. This is intent, not a task list:
live work is in the state area (`python tools/tools.py state read`), and completed reasoning
is in `decisions/`.

## Now

- Keep the [tool output contract](reference/output-contract.md) and the `v`-prefixed version
  display introduced in v0.5.0 as the interface: every new CLI line follows the contract,
  updates its exact-output test and owner README example, and keeps `check` green at the 75%
  coverage floor.
- Keep `python tools/tools.py` as the only documented entry; generated views keep
  `workspace` as the internal identifier (ADR 0024).

## Next

- Use the success-only `update notice` and explicit update timing settings in real sessions;
  decide whether failure reporting needs tuning, and whether a read-only `update plan` is
  justified by merge friction.
- Specialize a second host and fix the first friction it exposes.
- Record a live harness/model acceptance of the relay workflow using the manual evaluation
  method; it stays separate from the deterministic e2e and is not a CI gate (ADR 0033).

## Later

- Decide whether the sibling systems named in ADR 0012 (agent-knowledge and
  agent-papers) reuse this template or keep their own checkouts.

## Not planned

- A Python package or console script. This repository is a workbench, not a
  distribution; `pyproject.toml` is not part of the current design.
- A launcher, root wrapper or global short command. The entry is
  `python tools/tools.py`; a short name is a user's shell alias, not a repository
  artifact.
- A separate DSH host adapter. The DSH instance already runs on the base host
  through `[host].session_env`; a new host port is added only when the base
  ports cannot express an operation.
- A shared engine for the sibling systems. The template plus an independent
  checkout-run instance is the current unit.
- A tutorial: the readers are agents and one owner, not a class of learners.
- A changelog: tags and git history are the record; GitHub Release notes are optional, not a
  maintained document.
