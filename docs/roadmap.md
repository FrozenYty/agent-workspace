# Roadmap

What is not done yet, in the order it matters. This is intent, not a task list:
live work is in the state area (`workspace state read`), and completed reasoning
is in `decisions/`.

## Now

- Keep the behavior suite and the 75% coverage floor green; add a test when a
  new branch becomes risky.
- Use the specialization guide to create one real instance and fix the first
  friction it exposes.

## Next

- Establish the family template shared with the knowledge and papers systems.
- Install the launcher for a first specialized instance and prove the process.

## Later

- Add the DSH host adapter and run a real instance against it.
- Decide whether the family needs a shared engine or remains a set of independent
  checkout-run workspaces.

## Not planned

- A Python package or console script. This repository is a workbench, not a
  distribution; `pyproject.toml` is not part of the current design.
- A tutorial: the readers are agents and one owner, not a class of learners.
- A changelog: git history is the record; release notes will be written only when
  the repository is published.
