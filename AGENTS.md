# Workspace contract

This repository is a checkout-run workbench, not a Python package. The artifact beats every
description of it, including this page, and **done means a check that can fail**, never a feeling.

## Start

1. Read `README.md`, this page and `docs/reference/architecture.md`.
2. Run `python tools/tools.py state read` (or `workspace state read` when the launcher is
   installed). Read the current view and any hand-off before writing.
3. Run `python tools/tools.py spec` to see the commands enabled in this instance. Run
   `python tools/tools.py check` before you change anything, so a pre-existing failure is not
   attributed to your work.
4. Use `.agents/skills/` when a task matches a method. A skill is self-contained; optional
   capabilities are checked in its `Before you start` section, not assumed.
5. Read `docs/reference/host-facts.md` before changing host configuration, and
   `docs/how-to/specialize.md` before making a new instance.
6. When a local fact or policy is needed and `handbook` is enabled, run
   `python tools/tools.py handbook list`; the generated catalog is
   `.agents/handbook/index.md`.

## Work

- Read state before acting. State records what is true now; `current.md` and `history.md` are
  generated views and are never hand-edited.
- Declare or claim shared work through the state protocols the instance enables. Do not write over
  another session's record.
- Put durable facts in state. Put only evidence-backed, reusable claims in memory. Put disposable
  work and caches in `tmp/`.
- A generated view, a memory index or a lease view is read, not edited. Run the owning command.
- One writer per generated file or shared scope. If you cannot separate two writes, sequence them.
- Use the host for files, time and session identity. Do not read the session environment or replace
  files directly.
- Commit only when the request calls for it. Run `check` again after the final change; run pytest
  when behavior changed.
- Record work that outlives the session with a hand-off through the state area. A successor must be
  able to answer four questions from it alone: what is true now, what to do first, what was tried
  and failed, and what will bite.

## Where a thing goes

- `.agents/state/` — records and views of what is true now;
- `.agents/memory/` — only when the optional memory tool is enabled;
- `.agents/identity/` — only when the optional identity tool is enabled;
- `.agents/skills/` — one self-contained method per directory;
- `tmp/` — disposable scratch and regenerable caches, never a deliverable;
- `docs/` — explanation, reference, how-to and decisions (root pages: `README.md`, `roadmap.md`);
- `tools/` — programs, source only;
- `tests/` — the behavior suite: unit, integration, and e2e when present.

Do not invent a directory for something that belongs in one of these. Do not add `.gitkeep`.
Do not leave a stray file at the repository root.

## Boundaries

- No Python package, console script or `pyproject.toml`; specialization edits the checkout, not a
  distribution.
- No central index of tools, skills or documents; the directory and its owner page are the index.
- No second skill loader or catalog; a harness discovers `.agents/skills/`, and the workspace only
  checks the package contract.
- No cache beside source. Python bytecode is never written; other caches live under
  `tmp/cache/<tool>/`.
- Optional tools are absent when disabled: they contribute no commands and no area. Do not create a
  local substitute or copy their data into state or tmp.
- English is the language of the artifact and the code. The conversation may speak another
  language; the repository does not.

## Finish

Always run:

```text
python tools/tools.py check
```

When code or tests changed, also run:

```text
python -B -m pytest
```

`check` is the structural gate over the current tree. `pytest` is the reference implementation's
behavior gate; a configured workspace that only changed config, state, memory or skills does not
need it. Report in three parts: what changed, how it was verified, and what is left.

Design reasons live in `docs/explanation/philosophy.md` and
`docs/explanation/tool-design.md`. The skill package contract is
`docs/reference/skills.md`. The tool boundary lives in `tools/README.md`.
