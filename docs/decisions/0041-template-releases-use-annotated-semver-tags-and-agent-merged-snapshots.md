# 0041 — Template releases use annotated SemVer tags and Agent-merged snapshots

- **Status:** Accepted
- **Date:** 2026-12-17
- **Supersedes:** —
- **Superseded by:** —

## Context

A specialization needs to know which template release it is based on and how to obtain a newer
one without turning the workspace into an auto-updating product. The template had no release
identity, no version marker and no pull-side update path. Git history alone cannot tell a user
which commit was a supported release or which local files are template-owned.

Template update tools commonly use a tagged version plus a three-way merge (base template, new
template, local checkout). Two full snapshots are more reliable for an Agent than a patch:
the local checkout is specialized and may have diverged, and a patch cannot carry the base tree
needed to distinguish local edits from template edits.

The GitHub REST API is not a dependable discovery channel: unauthenticated limits are shared
behind a NAT, and compare responses truncate large changesets. The workspace is already a Git
checkout; annotated tags and shallow clones give the same release facts without an API token or
rate limit. A template cache must also not become a second version record or a merge engine.

[ADR 0046](0046-add-a-cached-update-notice.md) later adds the passive `update notice` command
and a disposable notice cache; the release, snapshot, merge-ownership and offline-`check`
boundaries here remain unchanged.

## Decision

### 1. Releases are annotated SemVer tags; the local marker is `VERSION`

- A release is an **annotated** tag matching `vMAJOR.MINOR.PATCH` or
  `vMAJOR.MINOR.PATCH-prerelease`. Lightweight and non-SemVer tags are not releases. Build
  metadata (`+...`) is not part of a v1 release tag because it does not affect SemVer
  precedence and would make "latest" ambiguous.
- Pre-release tags participate in latest selection using SemVer precedence:
  `v0.2.0-rc.1 < v0.2.0`; numeric identifiers compare numerically, alphanumeric identifiers
  lexically, and pre-release identifiers precede the stable release. Untagged `main` commits are
  never advertised.
- The root `VERSION` file contains the exact tag this checkout is based on, one line such as
  `v0.1.0`. It is template-owned and is copied with the template. There is no base SHA in config
  and no second version file.
- A release is published by changing `VERSION`, passing the gates, committing, creating
  `git tag -a vX.Y.Z -m "..."` and pushing the tag. GitHub Releases are optional notes and are
  not read by the update tool. The initial release is `v0.1.0`.

### 2. `update` is a required tool with no protocol

- `update` has commands `status` and `download`, no area and no durable records. Its manifest
  declares `protocol = "none"`. Tags, `VERSION` and `sync:` commits already own release history;
  an update state protocol would duplicate that truth.
- `update status` is an explicit, **strictly read-only** network query. It reads local `VERSION`,
  the configured Git source and annotated tags, then reports up to date, update available or
  local ahead. Success exits 0, including when an update exists; inability to query exits 2.
- `update download` is the only command that manages update cache and writes only under
  `tmp/cache/update/`. It does not change tracked files, `VERSION`, config, the workspace's git
  remotes or records.
- The top-level `check` stays an offline, deterministic local gate. The update tool contributes
  a local `check(ctx)` for `VERSION` syntax and the non-empty source setting; it never queries
  tags or the network. There is no `update check` command.

### 3. Git-native transport; no GitHub API

- Tag discovery uses `git ls-remote --tags <source>` and accepts only SemVer tags with a peeled
  `^{}` commit, which proves annotation. No remote is added and no workspace Git state is
  written.
- Download uses two shallow clones pinned to the peeled commits: one for the local release and
  one for the target release. HEAD must equal the peeled commit and the snapshot `VERSION` must
  equal its tag. The clone's `.git` is removed, and clone runs without templates or submodules.
- The source is a configured Git URL or path under `[tools.update].source`; forks can point
  elsewhere. No token is stored; `GIT_TERMINAL_PROMPT=0` prevents interactive prompts.
- Status shows release tags and a GitHub compare URL when the source is a GitHub URL. It does
  not fetch commit lists or release notes in v1; the downloaded snapshots and changed-path list
  are the review surface.

### 4. Per-target cache, complete snapshots, Agent-owned merge

- Cache is per target release:

  ```text
  tmp/cache/update/<target-release>/
    update.toml
    from/       # local release template
    to/         # target release template
  ```

  The parent names the target; `from/` and `to/` are semantic roles, not repeated versions.
  Each snapshot is a complete tree. `update.toml` records source, time, versions, commits,
  releases crossed, optional compare URL, changed paths and the merge guide path. There is no
  generic `manifest.json` and no separate patch.
- `update download` builds a staging directory, then atomically replaces the target release
  directory. An existing target is overwritten; other target directories are untouched; a
  failed download leaves the existing target cache intact. Old target caches are disposable
  and are not auto-deleted; `tmp cache clean update` clears them. `status` never touches cache.
- The tool stops after writing the cache. It has no merge, conflict classification, ownership
  automation, `plan` or `apply` command. An Agent follows
  [the template update how-to](../how-to/apply-template-update.md), compares `from/`, `to/` and
  the local checkout, preserves instance-owned files and records, runs the gates, updates
  `VERSION` last and commits `sync: agent-workspace@vX.Y.Z — ...`.

## Rationale

- A tag is an immutable, reviewable release boundary; `VERSION` tells any reader which boundary
  the workspace came from without a config knob or a history lookup. Pre-releases stay usable
  without a second channel when the owner wants them.
- Git-native discovery avoids API rate limits, tokens and shared-NAT failures while directly
  proving annotated tags. The workspace already depends on Git for its history and sync method.
- Complete `from/` and `to/` trees make the three-way comparison explicit and robust for a
  specialized checkout. Full snapshots are small (the template is under 1 MiB), and they avoid
  patch-application and sparse-snapshot failure modes.
- Per-target directories make overwrite local and make stale caches harmless; they also keep
  `status` purely observational. Disposable cache does not need a garbage collector.
- The tool boundary stops at material delivery. Merge decisions depend on local records and
  ownership, which only an Agent can judge; automating them would be a second, weaker owner.

## Consequences

- Root `VERSION`, tool tables, root architecture, config order and test expectations add one
  required tool and one version marker. No state protocol, area or prefix is added.
- `update status` requires `git`, a configured source and network access; `check` does not.
- `update download` requires Git and cache space under `tmp/cache/update`; snapshots never enter
  Git and no remote is created.
- Update tests use local bare repositories with annotated tags, so the suite has no network
  dependency. They cover SemVer precedence including pre-releases, read-only status, cache
  overwrite/preservation and the local gate.
- Existing specializations gain `VERSION` and the update tool through a normal template sync;
  they do not need existing records rewritten. Their `config.toml` must merge the new
  `[tools.update].source` setting.

## Revisit when

- release notes or commit subjects must appear in status; an optional read-only metadata channel
  can be added without changing the tag/version contract;
- build metadata must identify releases; a deterministic tie-break must be defined first;
- template size or clone cost makes two full snapshots impractical; a verified sparse-pair
  format can replace the download payload while keeping the Agent merge boundary;
- a second tool needs Git/network access and a shared host port becomes justified;
- signatures or provenance beyond GitHub TLS and annotated tags are required.
