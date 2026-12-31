# Specialize this checkout

A specialization is one configured checkout: its own `config.toml`, areas and session binding.
It is not a package install and it does not copy another workspace's records.

This page is the manual procedure and command reference. If an AI assistant is running the setup,
it follows [start.md](start.md); both use the [optional-tool policy](../reference/optional-tools.md).
To take a change that is true for every instance back to the template, see
[sync a generic change back to the template](sync-with-template.md).

## Before you start

- Python 3.11 or newer.
- A fresh clone of this repository, or a deliberate copy of the template.
- If copying instead of cloning, exclude `.git`, the root `tmp/`, `__pycache__` and
  `.pytest_cache`; keep `tools/tmp/`.
- Read [`host-facts.md`](../reference/host-facts.md) and the
  [optional-tool policy](../reference/optional-tools.md).
- Know which harness will provide the session environment variable.
- Do not install `tests/requirements.txt`: the behavior suite belongs to maintainers, not to a
  configured workspace.
- Do not create records, roles, tenure records, pages or entries to "test" the setup. Read-only
  verification is enough; an empty state and an absent or zero-page handbook are valid.

## Choose the workspace facts

Edit `config.toml` in this order:

```toml
[host]
name = "<workspace label>"
session_env = "<the harness variable>"

[repo]
command = "workspace"
```

- `host.name` is a label, not a dispatcher.
- `session_env` must be the exact variable the harness sets. If it is wrong, every
  `requires_session` command refuses. `host check` reports a `session.id` row; a warning there
  means the binding is unresolved.
- `repo.command` is the internal identifier generated views print (`workspace` by default); it is
  not a command to run. The entry is `python tools/tools.py`; a short name is the owner's own
  shell alias or function, outside the repository.
- Leave `[ids].prefix_length` and tool history windows at their current values unless the owner
  asks to change them. Do not add a `[features]` table; each tool owns its settings under
  `[tools.<name>]`.

## Keep template release metadata

The required `update` tool uses two template-owned facts:

- Root `VERSION` names the template release this checkout is based on, such as `v0.1.0`. Keep it
  with the checkout; do not invent a local version for instance work. A fork starts from the
  release it copied.
- `[tools.update].source` is the Git URL the tool checks for newer releases. The template sets
  the upstream URL; a fork or private copy should point it at its own published template.

`python tools/tools.py update status` is an explicit read-only network query; `check` stays
offline and validates the local version marker, the source setting, the `notice` switch and the
timing/retry settings (`notice_ttl_hours`, `notice_timeout_seconds`, `git_timeout_seconds`,
`max_retries`, `total_timeout_seconds`). One update invocation's network work is bounded by
`max_retries` extra attempts per network operation and one shared `total_timeout_seconds`
deadline. To move to a later release, the Agent follows
[apply a template update](apply-template-update.md): download snapshots, merge by ownership,
run the gates, then update `VERSION`.

## Decide the optional tools

The `## Tools` table in [README](../../README.md) is the map: rows marked `optional` are the
optional tools, in canonical order. Whether to enable one is entirely the owner's choice. There
is no use-case criterion, no required rationale and no assistant-side selection:

- The owner may enable, skip, postpone, or enable all after seeing the itemized list; `spec`
  lists only enabled tools, so read the map rather than `spec` to discover options.
- For a manual setup, decide only the tools the owner chooses. For an assistant-led setup, follow
  [start.md](start.md) and the reply rules in
  [optional-tools.md](../reference/optional-tools.md).
- A tool that was never chosen stays off and has no commands or area. Do not create its area,
  generated views or placeholders by hand, and do not copy its data elsewhere.
- For each chosen tool, follow its owner README's `## Enablement`: the exact config switch, folds,
  indexes and checks, plus its `Verify` and `Disable and roll back` sections. Areas and views are
  created by those owning commands, not by editing `config.toml`.
- Enabling does not create user records. Empty generated areas/views are allowed.
- Disabling is not deletion. Disabling a tool removes its commands and any protocol registration
  it owns; authored data remains unless the owner deliberately removes it. If a future tool
  registers protocols or records in another tool, a simple disable can be unsafe; follow its
  `Disable and roll back` instructions rather than assuming a clean rollback to the template.

Handbook is not in this optional set. It is required and always available; it has no
`[tools.handbook]` enablement block. Its content is owner-authored: starting with no area or zero
pages is valid, and setup never creates a page or runs `handbook new` to prove the tool exists.
To use the handbook later, run `python tools/tools.py handbook routes` (startup step 20) to see
the active routes and page paths, and author a page when the owner has a durable local fact,
policy or reference file.

## Verify the host

```text
python tools/tools.py host check
```

Every base port should be `ok`. Read the `session.id` row, not only the exit code:

- `ok` with a session id means the binding resolves for this run.
- `warn` means the harness variable is unset or misnamed. Resolve `[host].session_env` with the
  owner, or report the limitation honestly; do not create a synthetic record to prove the
  binding and do not require a `requires_session` write command for setup.

## Verify the workspace

```text
python tools/tools.py startup
python tools/tools.py finish
python tools/tools.py spec
python tools/tools.py state read
python tools/tools.py handbook routes
python tools/tools.py handbook list
python tools/tools.py handbook check
python tools/tools.py check
```

- `startup` prints the ordered pre-work checklist: default template 10 `state read`, 20
  `handbook routes`, 30 `check`, 40 `spec`, 50 `update notice`. `finish` prints the closure
  checklist: default 10 `check`. Enabled optional tools may add their own read-only rows to
  either view; see [the lifecycle reference](../reference/lifecycle.md) and each owner README.
  Read each step's owner README `## Start` / `## Finish` and the kernel `spec` step in
  `tools/README.md`, carry out the steps in ascending order, and report a failed step rather
  than skipping it.
- `spec` must list exactly the tools and commands enabled in this workspace; it is the capability
  inventory and carries no `startup`/`finish` array or order fields. The ordered obligations are
  in the generated `startup` and `finish` views.
- `state read` prints the current view; an empty state is valid at the start.
- `handbook routes` prints `routes: 0` for an empty handbook (or the active routes with page
  paths and triggers); `handbook list` prints `routes: 0`; `handbook check` passes with an absent
  area or zero pages. Do not author a page merely to make verification look populated.
- Run the `Verify` commands in each enabled tool's `## Enablement` and read their observable
  result.
- `check` proves the layout, contracts and enabled tools; it must exit 0. It is necessary, not a
  substitute for the owner README checks. Do not edit generated views to make it pass.
- A configuration-only specialization is verified by read-only checks and the enabled tools'
  `Verify` steps; pytest is the reference behavior gate and normalizes a temporary copy, so it
  can still run there but is not part of specialization. If code or tests changed, AGENTS.md
  requires pytest. See [ADR 0036](../decisions/0036-pytest-runs-on-a-normalized-reference-copy.md).

## Done when

- [ ] `python tools/tools.py startup` and `python tools/tools.py finish` ran in ascending order;
      each tool step's owner README `## Start` / `## Finish` and the kernel `spec` step in
      `tools/README.md` were followed, and no failed step was silently skipped.
- [ ] The host facts and chosen optional tool switches are in `config.toml`, in canonical order.
- [ ] `host check` has no base failure, and its `session.id` row is `ok` or the limitation is
      explicitly reported.
- [ ] `spec` reflects exactly the chosen optional tools; no disabled optional tool appears.
- [ ] The required handbook is available, its existing routes were read when present, and no page
      was authored for setup.
- [ ] Each enabled tool's `Verify` passes and `check` exits 0.
- [ ] No optional area exists for a tool that was never enabled.
- [ ] No user record of any kind was created to prove the setup; empty generated views are the
      only new empty artifacts.
- [ ] The owner knows what is enabled, what remains empty, and how to disable each enabled tool.
- [ ] Changes are in `config.toml` and the working tree; commit only when the owner asks, and do
      not add a remote, install software, or write secrets.
