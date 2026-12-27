# Apply a template update

This is the Agent-owned procedure for moving a specialization to a newer template release. The
`update` tool reports, prints a cached notice and downloads; it never merges, applies, commits
or touches workspace records. Read `tools/update/README.md` for the release and cache contract.

**Owner shortcut:** ask your AI assistant: "Check for a template update and apply it if
appropriate; follow `docs/how-to/apply-template-update.md`." The assistant owns the steps below;
the owner decides whether to take a pre-release or a release that needs conflict resolution.

## Before you start

- Read `AGENTS.md`, the current state view, `tools/update/README.md` and, for vocabulary,
  [workspace concepts](../reference/concepts.md).
- `update status`, `update notice` and `update download` require `git` on `PATH` and network
  access to the configured template source; `check` remains offline. `update notice` is only a
  cached reminder and writes `tmp/cache/update/notice.toml`; it never downloads or applies.
- Have a clean or understood working tree. Do not start a merge over unrelated edits.
- Run `python tools/tools.py update status`. It is read-only and tells you local and latest
  versions. Update releases may be pre-releases; compare the versions and decide whether the
  owner wants this one.
- If a Start-time `update notice` pointed here, `update status` is still the live source of
  truth: the notice may be up to `notice_ttl_hours` old, or throttled by a failed attempt.
- If status says `up to date` or `local version is ahead`, there is nothing to download.

## Download the snapshots

```text
python tools/tools.py update download
```

The bundle for a target release is:

```text
tmp/cache/update/<target-release>/
  update.toml
  from/       # the template at your local VERSION
  to/         # the template at the target VERSION
```

`update.toml` records the versions and commits, the releases crossed, changed paths and this
guide. `from/` and `to/` are pristine template snapshots, not your workspace. Your local
checkout is the third tree. No downloaded template code is executed.

The bundle is cached data. Running `update download` again replaces that target directory only;
other target directories remain. `python tools/tools.py tmp cache clean update` removes the
whole update cache when you are finished. Leaving old target directories is harmless.

## Ownership

Use the local, `from/` and `to/` trees to decide every conflict. A path belongs to one category:

| Category | Paths | Rule |
|---|---|---|
| template-owned | `tools/`, `tests/`, `docs/`, `.agents/skills/`, `.github/`, `README.md`, `AGENTS.md`, `LICENSE`, `.gitattributes`, `pytest.ini`, `VERSION` | Take `to/` changes; re-apply local template edits intentionally. `VERSION` is copied last. |
| instance-owned | `config.toml`, `.agents/state/entries/`, `.agents/handbook/` (pages, user files and its generated index/routes), optional areas (`.agents/identity/`, `.agents/memory/`), `.agents/sessions.md`, `tmp/` | Never copy over. Merge `config.toml` by hand; keep local records and settings. |
| generated | state views such as `.agents/state/current.md` and `history.md`, tool indexes/views | Do not merge or hand-edit. Regenerate with the owning command. |
| local-only | files that exist only because this instance added them | Keep them; take `to/` only if it adds the same path. |

`.agents/state/README.md` and other policy pages under `docs/` are template-owned, but if this
instance deliberately edited one, treat it as a conflict and merge it by hand. Do not copy a
template README over a locally owned decision without reading it.

A template change may make an optional tool required and retire its enablement switch (ADR 0043
did this for handbook). Remove the legacy `[tools.<name>] enabled` block from local `config.toml`;
keep the existing area, pages and files, and treat its generated views as generated and
instance-owned. Do not copy an empty area from `to/` over authored pages. The required tool's
check now always runs; an existing empty or absent area stays valid.

## Merge

1. Read `update.toml` and compare `from/` with `to/` to see what the template changed:

   ```text
   git diff --no-index tmp/cache/update/v0.2.0/from tmp/cache/update/v0.2.0/to
   ```

2. Compare the local files with `from/` to see what this instance changed. Files unchanged
   locally can move to `to/` directly. Files changed only locally stay local. Files changed on
   both sides need a three-way manual merge: keep the local intent and apply the template intent.
3. Apply additions, modifications and deletions from `to/`; for a rename, move the local content
   to the new path instead of leaving both. Resolve conflicts by hand; do not use `git merge`,
   `git pull` or a remote.
4. Preserve instance-owned files and local records. Do not copy the template's `config.toml`
   over your own; merge new settings (for example a new tool's default setting) into it.
   Never copy `tmp/` from a snapshot.
5. Regenerate generated views with their owning commands. Do not copy generated files from `to/`.
6. Run the gates before marking the update applied. `check` always runs; pytest is proportional
   to the change and the template's release CI already ran the full suite on the exact `to/`
   snapshot:

   ```text
   python tools/tools.py check
   python -B -m pytest -q tests/integration/tools/<changed-tool>   # when tool code changed
   ```

   - docs, README, AGENTS, skills or handbook text only → `check` is enough;
   - clean template-owned merge with no local edits to tools/tests → do not run full pytest by
     default; run the owning tool tests when that tool's code or tests changed;
   - shared core/kernel/host/test-harness changes (`tools/kernel.py`, `tools/lib.py`,
     `tools/host/**`, `tests/support.py`, `tests/conftest.py`, `pytest.ini`), a merge conflict, or
     any local edit to template code/tests → run the full parallel suite:
     `python -B -m pytest -q -n 8`. CI runs the full suite for every release.
   When the scope is uncertain, run the full suite. Tests normalize a temporary copy and run
   in-process; see [tests/README.md](../../tests/README.md).
7. Only after the whole merge and the gates pass, copy the target release marker:

   ```text
   cp tmp/cache/update/v0.2.0/to/VERSION VERSION
   ```

   Use the actual target directory. Do not edit `VERSION` early: it is the record that the
   update was applied, and `update status` compares it with upstream.
8. Commit the merged result with the template version in the message:

   ```text
   sync: agent-workspace@v0.2.0 — <change>
   ```

   Do not add a remote or merge git histories. The template commit SHA is in `update.toml` if
   a reader needs the exact source.
9. After the commit and a final `check`, optionally clean the cache:
   `python tools/tools.py tmp cache clean update`. Then `python tools/tools.py update status`
   should report up to date for that release (unless a newer release exists).

## If the update cannot be completed

- Leave `VERSION` at the old version and keep the target cache for retry.
- Do not claim the update is applied, and do not commit a half-merged `VERSION` bump.
- Resolve conflicts or ask the owner; do not replace instance records with template files.
- A failed `update download` leaves an existing target cache untouched. Re-run download or use
  `tmp cache clean update` to discard cached data.

## Do not

- Do not add a git remote to the specialization.
- Do not merge the template and specialization histories.
- Do not overwrite `config.toml`, state entries, optional areas, sessions or records with
  template files.
- Do not execute downloaded template code during status/download.
- Do not edit `VERSION` before the merge passes its gates.
- Do not use an untagged template commit or a lightweight tag as a release.
