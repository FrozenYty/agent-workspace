# Workspace contract

This repository is a checkout-run workbench, not a Python package. The artifact beats every
description of it, including this page, and **done means a check that can fail**, never a feeling.

## Start

1. Read `README.md`, this page and `docs/reference/architecture.md`.
2. Run `python tools/tools.py state read`. Read the current view and any hand-off before writing.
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

- Read state before acting. State records the current work truth; its views are generated.
- Declare or claim shared work through the state protocols the instance enables. Do not write over
  another session's record.
- Put a current local fact or policy in handbook; put an evidence-backed reusable claim in memory;
  put disposable work and caches in `tmp/`.
- Identity is a lease, not a knowledge store. When identity is enabled, read its current view before
  assume, release or takeover.
- A generated view is read, not edited: state views, memory index, handbook index/routes and lease
  views. Run the owning command.
- One writer per generated file or shared scope. If you cannot separate two writes, sequence them.
- Use the host for files, time and session identity. Do not read the session environment or replace
  files directly.
- Commit only when the request calls for it. Run `check` again after the final change; run pytest
  when behavior changed.
- Record work that outlives the session with a hand-off through the state area. A successor must be
  able to answer four questions from it alone: what is true now, what to do first, what was tried
  and failed, and what will bite.

## Where a thing goes

Tool order is canonical: `host`, `check`, `state`, `tmp`, `handbook`, `identity`, `memory`. The
tool-owned area rows below follow it; skills and repository directories follow because they are
not tools.

| Area | Holds | Availability |
|---|---|---|
| `.agents/state/` | current work truth and its generated views | always |
| `tmp/` | disposable work and regenerable caches | always |
| `.agents/handbook/` | user-owned current local facts, policies and files; pages self-register by key | optional |
| `.agents/identity/` | one durable persona lease; not a knowledge store | optional |
| `.agents/memory/` | evidence-backed reusable claims with review | optional |
| `.agents/skills/` | one self-contained method per directory | always |
| `docs/` | design explanation, reference, how-to and decisions | always |
| `tools/` | programs, source only | always |
| `tests/` | behavior suite: unit, integration, e2e when present | always |

Do not invent a directory for something that belongs in one of these. Do not add `.gitkeep`.
Do not leave a stray file at the repository root.

## Boundaries

- No Python package, console script or `pyproject.toml`; specialization edits the checkout, not a
  distribution.
- No hand-maintained corpus index; generated views are allowed. The directory, its owner page and
  its generated index are the discovery surface.
- No second skill loader or catalog; a harness discovers `.agents/skills/`, and the workspace only
  checks the package contract.
- No cache beside source. Python bytecode is never written; other caches live under
  `tmp/cache/<tool>/`.
- Optional tools are absent when disabled: they contribute no commands and no area. Do not create a
  local substitute or copy their data into state or tmp.
- English is the language of the artifact and the code. The conversation may speak another
  language; the repository does not. Handbook user documents may keep their own language; generated
  handbook files and frontmatter stay English.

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
behavior gate; a configured workspace that only changed config, state, memory, handbook or skills does
not need it. Report in three parts: what changed, how it was verified, and what is left.

Design reasons live in `docs/explanation/philosophy.md` and
`docs/explanation/tool-design.md`. The skill package contract is
`docs/reference/skills.md`. The tool boundary lives in `tools/README.md`.
