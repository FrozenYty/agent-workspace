# Workspace contract

This repository is a checkout-run workbench, not a Python package. The artifact beats every
description of it, including this page, and **done means a check that can fail**, never a feeling.

## Start

1. Read `README.md`, this page, the [docs router](docs/README.md) and
   `docs/reference/architecture.md`; [workspace concepts](docs/reference/concepts.md) is the
   one-page vocabulary map. If the checkout is not specialized yet (template defaults; see
   `docs/reference/optional-tools.md`), or the owner asks to configure or reconfigure it,
   follow `docs/how-to/start.md` first; optional-tool policy is
   `docs/reference/optional-tools.md`.
2. Run `python tools/tools.py state read`. Read the current view and any hand-off before writing.
3. Read `.agents/handbook/routes.md` when it exists and open each active page whose `when`
   applies to the work you are about to do, before acting. This is a required read step; an
   absent routes file means no local policy is registered. Do not author a page merely to
   satisfy it; handbook content is owner-owned.
4. Run `python tools/tools.py spec` to see the commands enabled in this instance. Run
   `python tools/tools.py check` before you change anything, so a pre-existing failure is not
   attributed to your work.
5. Use `.agents/skills/` when a task matches a method. A skill is self-contained; optional
   capabilities are checked in its `Before you start` section, not assumed. A skill may check
   `spec`; it never enables a tool.
6. Read `docs/reference/host-facts.md` before changing host configuration, and
   `docs/how-to/specialize.md` before making a new instance.
7. Before using an area, read its owning tool's README and current view; `docs/reference/roles.md`
   and the table below map owners to areas. Optional tools may be disabled; do not assume one is
   present, and do not create its area or a substitute.
8. For a template update, `python tools/tools.py update status` is an explicit read-only network
   query, not part of `check`. `update download` writes only `tmp/cache/update/`; merging from
   the `from/` and `to/` snapshots is Agent-owned, and `VERSION` changes last. Follow
   [apply a template update](docs/how-to/apply-template-update.md).
9. Run `python tools/tools.py update notice` once at Start. It is a cached reminder that
   writes only `tmp/cache/update/notice.toml` and never affects `check`. If it prints an update
   line on stdout, tell the owner and ask whether to inspect or apply it; do not download or
   merge without the owner's decision. If it prints `update: check failed ...` on stderr and
   exits 2, tell the owner that the update check failed; do not report the checkout as up to
   date, and continue the task. Do not run `update status` automatically; the owner can ask
   for details.

## Work

- Read state before acting. State records the current work truth; its views are generated.
- Declare or claim shared work through the state protocols the instance enables. Do not write over
  another session's record.
- Follow the [tool output contract](docs/reference/output-contract.md): stdout is the answer,
  stderr is why there is no answer; exit 1 is a negative verdict, exit 2 means the command could
  not produce a result and exit 3 is a refusal. Read results and findings from stdout; report
  version surfaces with the `v`-prefixed release tag (`workspace v0.5.0`). When you change CLI
  output, update its exact-output test and owner README/example in the same change.
- Put each artifact in the area that owns it (see the table below and `docs/reference/roles.md`);
  each owner README defines what belongs there. Do not use another tool's area as a substitute.
- Durable local facts, policies and files belong in `.agents/handbook/`; disposable task material
  belongs in `tmp/scratch`, and tool caches in `tmp/cache/<tool>/`. Never use a handbook page as
  scratch or treat `tmp/` as a durable record.
- Before creating a file, name its owner and deterministic location from the table below. A
  temporary probe is still a file: create a `tmp/scratch` entry for work that belongs in the
  workspace, or use the system temporary directory only when it must not enter it; never write
  directly into `tmp/` or the repository root. Harness-owned runtime temp (snapshots, spill files,
  sandbox private temp) is not workspace scratch: do not redirect it into `tmp/`, and do not clean
  it with `tmp` commands. See [ADR 0044](docs/decisions/0044-harness-runtime-temp-stays-outside-the-workspace.md).
- Read a tool's current view before acting on its records. A lease is not a knowledge store; when
  a tool owns personas or leases, read its current view before assuming, releasing or taking over.
- A generated view is read, not edited. Run the owning command.
- One writer per generated file or shared scope. If you cannot separate two writes, sequence them.
- Use the supplied `ctx`/host for workspace files, time and session identity; tools never create
  module-level workspace state. Do not read the session environment or replace workspace files
  directly.
- Commit only when the request calls for it. Run `check` again after the final change; run pytest
  when behavior changed.
- Record work that outlives the session with a hand-off through the state area. A successor must be
  able to answer four questions from it alone: what is true now, what to do first, what was tried
  and failed, and what will bite.

## Where a thing goes

Tool order is canonical (see `docs/reference/architecture.md` and `docs/reference/roles.md`). The
tool-owned area rows below follow it; skills and repository directories follow because they are
not tools.

| Area | Holds | Availability |
|---|---|---|
| `.agents/handbook/` | user-owned current local facts, policies and files; pages self-register by key; routes are read at Start; empty is valid | required |
| `.agents/state/` | current work truth and its generated views | required |
| `tmp/` | managed disposable work: `scratch/` entries via `tmp scratch new` and tool-owned caches/probes under `cache/<tool>/`; root holds only `index.md` and kind dirs | required |
| `.agents/identity/` | durable persona cards and their session lease; anonymous until assumed; not a knowledge store | optional |
| `.agents/memory/` | evidence-backed reusable claims with review | optional |
| `.agents/skills/` | one self-contained method per directory | always |
| `docs/` | design explanation, reference, how-to and decisions | always |
| `tools/` | programs, source only | always |
| `tests/` | behavior suite: unit, integration, e2e when present | always |

Do not invent a directory for something that belongs in one of these. Do not add `.gitkeep`.
Do not leave a stray file at the repository root. The root is authored-only (plus the runtime
`tmp/`): no cache, probe, log or generated file belongs there. See
[ADR 0034](docs/decisions/0034-tool-output-has-one-deterministic-location.md).

## Boundaries

- No Python package, console script or `pyproject.toml`; specialization edits the checkout, not a
  distribution.
- No hand-maintained corpus index; generated views are allowed. The directory, its owner page and
  its generated index are the discovery surface.
- No second skill loader or catalog; a harness discovers `.agents/skills/`, and the workspace only
  checks the package contract.
- No cache or probe beside source. Python bytecode is never written; tool-owned caches and
  transient probes live under `tmp/cache/<tool>/`. The repository root is authored-only.
- Handbook is required, but its content is owner-authored: an absent area or zero pages is valid,
  and setup or update never creates a page. Keep durable local facts, policies and files there;
  scratch, drafts, downloads and generated caches stay in `tmp/`.
- Optional tools are off by default and enabled only by the owner's explicit choice; never infer
  consent from a task, role, silence, or earlier setup. A disabled optional tool contributes no
  commands and no checks; a tool that was never enabled has no area, and disabling does not delete
  authored data. Do not create a local substitute or copy an area's data into another area.
  Follow the owner README's `Disable and roll back`, especially where another tool's records
  depend on a protocol it registers.
- English is the language of the artifact and the code. The conversation may speak another
  language; the repository does not. User-owned documents in an area whose owner README allows
  may keep their own language; generated files and frontmatter stay English.

## Finish

Always run:

```text
python tools/tools.py check
```

When code or tests changed, run the affected pytest targets. Run the full parallel suite:

```text
python -B -m pytest -q -n 8
```

for shared core/kernel/host/test-harness changes (`tools/kernel.py`, `tools/lib.py`, `tools/host/`,
`tests/support.py`, `tests/conftest.py`, `pytest.ini`), local code/test conflicts or edits, and
before a release. CI runs the full suite. For a template update, follow
[apply a template update](docs/how-to/apply-template-update.md): a clean template-owned merge does
not default to full pytest; changed tools get their targeted tests, and `check` always runs.

`check` is the structural gate over the current tree. `pytest` is the reference implementation's
behavior gate; a configured workspace that only changed config, records or skills does not need
it. Before reporting, run `git status --short`: untracked entries at the repository root are stray.
A red `check` is not done: fix the problems you introduced, including probe files and leftover
temporary directories; if a problem remains, name its path and cause. Report in three parts: what
changed, how it was verified, and what is left.

Design reasons live in `docs/explanation/philosophy.md` and
`docs/explanation/tool-design.md`. The optional-tool policy is
`docs/reference/optional-tools.md`; the skill package contract is
`docs/reference/skills.md`; the tool boundary lives in `tools/README.md`; the output interface is
the [tool output contract](docs/reference/output-contract.md).
