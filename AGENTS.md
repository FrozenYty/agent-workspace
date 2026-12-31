# Workspace contract

This repository is a checkout-run workbench, not a Python package. The artifact beats every
description of it, including this page, and **done means a check that can fail**, never a feeling.

## Start

1. Read this page and the [docs router](docs/README.md); use [README](README.md),
   [architecture](docs/reference/architecture.md) and
   [workspace concepts](docs/reference/concepts.md) as needed. If the checkout is not specialized
   yet (template defaults; see `docs/reference/optional-tools.md`), or the owner asks to configure
   or reconfigure it, follow `docs/how-to/start.md` first.
2. Run `python tools/tools.py startup`, the pre-work phase view; the
   [Start and finish lifecycle](docs/reference/lifecycle.md) owns phase admission and the current
   order map. Read each tool step's owner README `## Start`; the kernel `spec` step is described
   in `tools/README.md`. Carry out the steps in the ascending order shown. Report a failed
   startup step to the owner and follow that README; do not silently skip it or claim success.
3. Use `.agents/skills/` when a task matches a method. A skill is self-contained; optional
   capabilities are checked in its `Before you start` section, not assumed. Enablement is not
   use; a skill may check `spec` and never enables a tool.

## Work

- Read state and local policy through the startup steps before acting. State records the current
  work truth and its views are generated; declare or claim shared work through the state protocols
  the instance enables. Do not write over another session's record.
- Follow the [tool output contract](docs/reference/output-contract.md): stdout is the answer,
  stderr is why there is no answer; exit 1 is a negative verdict, exit 2 means the command could
  not produce a result and exit 3 is a refusal. Read results and findings from stdout; report
  version surfaces with the `v`-prefixed release tag (`workspace v0.12.1`). When you change CLI
  output, update its exact-output test and owner README/example in the same change. Generated
  views follow the [view format](docs/reference/view-format.md): record inventories are tables;
  checklists, stable ledgers and command output keep their own layouts.
- Before using an area, read its owning tool's README, any `## Start` section, any `## Finish`
  section that closes work in it, and the views it generates; `docs/reference/roles.md` and the
  table below map owners to areas. Optional tools may be disabled; do not assume one is present,
  and do not create its area or a substitute. When an enabled tool owns roles, read its current
  view before assuming, transferring, releasing or recovering a role; a role is a stewardship
  charter, not tool permission. If it reports that this session holds a role, load that role's
  current charter and let its Voice, Owns, Leaves, Overreach and Anchors shape how you act; an
  anonymous session never claims a role.
- Before changing host configuration, read `docs/reference/host-facts.md`; before making a new
  instance, read `docs/how-to/specialize.md`. A template update is an explicit, Agent-owned
  procedure in [apply a template update](docs/how-to/apply-template-update.md); `update status` is
  its read-only network query, not part of `check`, and the release/merge contract is
  [tools/update/README.md](tools/update/README.md).
- Put each artifact in the area that owns it; each owner README defines what belongs there. Do
  not use another tool's area as a substitute.
- Durable local facts, policies and files belong in `.agents/handbook/`; disposable task material
  belongs in `tmp/scratch` (create an entry with `python tools/tools.py tmp scratch new`), and
  tool caches in `tmp/cache/<tool>/`. Never use a handbook page as scratch or treat `tmp/` as a
  durable record. Read local routes through `handbook routes`; author a handbook page only for
  real durable content owned by the owner.
- Before creating a file, name its owner and deterministic location from the table below and the
  owner README. A temporary probe is still a file: create a `tmp/scratch` entry for work that
  belongs in the workspace, or use the system temporary directory only when it must not enter it;
  never write directly into `tmp/` or the repository root. Harness-owned runtime temp (snapshots,
  spill files, sandbox private temp) is not workspace scratch: do not redirect it into `tmp/`, and
  do not clean it with `tmp` commands. See
  [ADR 0044](docs/decisions/0044-harness-runtime-temp-stays-outside-the-workspace.md).
- A generated view is read, not edited. Run the owning command. One writer per generated file or
  shared scope; if you cannot separate two writes, sequence them.
- `.agents/sessions.md` is the kernel-written, check-owned session registry: read it when needed,
  never edit it by hand.
- Use the supplied `ctx`/host for workspace files, time and session identity; tools never create
  module-level workspace state. Do not read the session environment or replace workspace files
  directly.
- Commit only when the request calls for it. Run `check` again after the final change; run pytest
  when behavior changed.
- Record work that outlives the session with a hand-off through the state area, following the
  [session-lifecycle skill](.agents/skills/session-lifecycle/SKILL.md). A successor must be able to
  answer four questions from it alone: what is true now, what to do first, what was tried and
  failed, and what will bite.

## Where a thing goes

Tool order is canonical (see `docs/reference/architecture.md` and `docs/reference/roles.md`). The
tool-owned area rows below follow it; skills and repository directories follow because they are
not tools. Startup and finish orders are explicit command metadata, independent of this
canonical order ([ADR 0049](docs/decisions/0049-explicit-startup-order.md),
[ADR 0050](docs/decisions/0050-two-phase-lifecycle.md)).

| Area | Holds | Availability |
|---|---|---|
| `.agents/handbook/` | user-owned current local facts, policies and files; pages self-register by key; routes are read at Start via `handbook routes`; empty is valid | required |
| `.agents/state/` | current work truth and its generated views | required |
| `tmp/` | managed disposable work: `scratch/` entries via `tmp scratch new` and tool-owned caches/probes under `cache/<tool>/`; root holds only `index.md` and kind dirs | required |
| `.agents/identity/` | role cards (pure charters) and one append-only tenure `Events` log per role; anonymous until bound; not a knowledge store | optional |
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

- Each repository owns its own documentation and release record. This workspace's docs, roadmap
  and release notes describe this workspace only; a sibling repository owns its own versions,
  releases and contracts. Family links in the README are pointers, not places to copy a sibling's
  details.
- No Python package, console script or `pyproject.toml`; specialization edits the checkout, not a
  distribution.
- No hand-maintained corpus index; generated views are allowed. The directory, its owner page and
  its generated index are the discovery surface.
- No second skill loader or catalog; a harness discovers `.agents/skills/`, and the workspace only
  checks the package contract.
- No cache or probe beside source. Python bytecode is never written; tool-owned caches and
  transient probes live under `tmp/cache/<tool>/`. The repository root is authored-only.
- Handbook is required, but its content is owner-authored: an absent area or zero pages is valid,
  and setup or update never creates a page; scratch, drafts, downloads and generated caches stay
  in `tmp/`.
- Optional tools follow the [optional-tool policy](docs/reference/optional-tools.md); each owner
  README owns its effects and `Disable and roll back`.
- Start and finish are two distinct generated views built from static manifest metadata plus the
  kernel `spec` step. Finish is strictly read-only; optional-tool startup is read-only; only the
  documented required cache-writing startup step (`update notice`) writes its disposable cache.
  No config phase switch, footer, `spec` phase array or phase STM is added; see the
  [Start and finish lifecycle](docs/reference/lifecycle.md).
- Do not add a remote, write secrets, or commit and push without the owner's request.
- English is the language of the artifact and the code. The conversation may speak another
  language; the repository does not. User-owned documents in an area whose owner README allows
  may keep their own language; generated files and frontmatter stay English.

## Finish

1. Run `python tools/tools.py finish`, the closure gate. Read each finish step's owner README
   `## Finish`, carry out the steps in the ascending order shown, and report a failed finish
   step to the owner and follow that README; do not silently skip it or claim success. The
   [Start and finish lifecycle](docs/reference/lifecycle.md) owns phase admission and the current
   order map. The finish view includes `check` at order 10 and adds the read-only closure steps of
   enabled optional tools; startup and finish are distinct views. A red `check` is not done: fix
   the problems you introduced, including probe files and leftover temporary directories; if a
   problem remains, name its path and cause.
   If a finish step or any later action changes authored files or records after an earlier finish
   step passed, rerun `python tools/tools.py finish` before reporting so the final closure gate
   sees the final tree.
2. When code or tests changed, run the affected pytest targets. Run the full parallel suite:

   ```text
   python -B -m pytest -q -n 8
   ```

   for shared core/kernel/host/test-harness changes (`tools/kernel.py`, `tools/lib.py`,
   `tools/host/`, `tests/support.py`, `tests/conftest.py`, `pytest.ini`), local code/test
   conflicts or edits, and before a release. CI runs the full suite; release steps and the
   coverage gate live in [Versions and releases](tools/update/README.md#versions-and-releases)
   and [tests/README.md](tests/README.md#coverage). For a template update, follow
   [apply a template update](docs/how-to/apply-template-update.md): a clean template-owned merge
   does not default to full pytest; changed tools get their targeted tests, and `check` always
   runs.
3. `check` is the structural gate over the current tree. `pytest` is the reference
   implementation's behavior gate; a configured workspace that only changed config, records,
   docs or skills does not need it. If you loaded a skill this session, meet its `Done when`
   before reporting; name any unmet condition. Before reporting, run `git status --short` when the
   checkout is a git checkout: untracked entries at the repository root are stray. Report in
   three parts: what changed, how it was verified, and what is left.
