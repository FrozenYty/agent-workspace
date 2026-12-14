# Roadmap

What is not done yet, in the order it matters. This is intent, not a task list:
live work is in the state area (`workspace state read`), and completed reasoning
is in `decisions/`.

## Now

- Keep the behavior suite and the 75% coverage floor green; add a test when a
  new branch becomes risky.
- Install the launcher for one real instance and prove `workspace --help` and
  `workspace check` from its root.

## Next

- Add the first end-to-end test: a real instance, its installed launcher, and one
  complete workflow.
- Specialize a second host and fix the first friction it exposes.

## Later

- Decide whether the sibling systems named in ADR 0012 (agent-knowledge and
  agent-papers) reuse this template or keep their own checkouts.

## Not planned

- A Python package or console script. This repository is a workbench, not a
  distribution; `pyproject.toml` is not part of the current design.
- A separate DSH host adapter. The DSH instance already runs on the base host
  through `[host].session_env`; a new host port is added only when the base
  ports cannot express an operation.
- A shared engine for the sibling systems. The template plus an independent
  checkout-run instance is the current unit.
- A tutorial: the readers are agents and one owner, not a class of learners.
- A changelog: git history is the record; release notes will be written only when
  the repository is published.
