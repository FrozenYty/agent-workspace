# update — template releases and snapshots

`update` is a required tool with no area, no record protocol and no IDs. It reports whether
this workspace is based on an older template release and, on explicit request, downloads the
two template snapshots an Agent needs to merge an update. It never merges, applies, commits or
touches workspace records.

The tool manifest declares `protocol = "none"`; an update is not a state record. Git tags,
`VERSION` and the `sync:` commit are the durable history.

## Commands

```text
python tools/tools.py update status
python tools/tools.py update download
```

`status` is strictly read-only. `download` owns only the cache and writes only under
`tmp/cache/update/`. Neither command changes tracked files, `VERSION`, `config.toml`, Git
remotes or the session registry.

### `update status`

Reads the local root `VERSION`, the configured source and the source's annotated release tags.
It prints the local version, latest SemVer release and a status:

- `up to date` — local equals latest;
- `update available` — local is lower than latest;
- `local version is ahead` — local is higher than the latest upstream release (it need not be
  an upstream tag).

It also lists release tags between local and latest and a GitHub compare URL when the source
is a GitHub URL. It exits 0 when it completes, including when an update is available. Network,
configuration, `VERSION`, tag and git errors exit 2. A local version below the latest release
that is not an annotated upstream tag cannot provide a `from/` snapshot and is an error.

`status` is **not** a gate and does not call or affect `check`; the top-level `check` stays
offline and deterministic. There is no `update check` command.

### `update download`

Downloads the complete template trees for the local release and the latest release into:

```text
tmp/cache/update/<target-release>/
  update.toml
  from/             # the template at the local release
  to/               # the template at the target release
```

For example, from `v0.1.0` to `v0.2.0`:

```text
tmp/cache/update/v0.2.0/
  update.toml
  from/
  to/
```

The parent directory is the target release; `from/` and `to/` are semantic roles, not repeated
version names. Each snapshot has its own `VERSION` file. The two snapshots are complete trees;
they let an Agent compare `from/`, `to/` and its local checkout. The tool does not merge them
or decide conflicts.

`update download`:

- does nothing when the local version is up to date or ahead;
- clones each tag with a shallow clone, verifies the checkout commit matches the peeled commit
  from `git ls-remote`, verifies the snapshot `VERSION`, and removes the clone's `.git`;
- writes staging content first and atomically replaces the target release directory on
  success;
- replaces an existing target release directory; other target release directories are left
  alone;
- leaves the previous target cache intact if a download fails;
- never automatically removes old target directories. They are disposable caches; run
  `python tools/tools.py tmp cache clean update` when desired.

`update.toml` records the source, creation time, `from_version`/`from_commit`,
`to_version`/`to_commit`, all releases crossed, the optional compare URL, changed paths, and
the merge guide path. `changed_files` is computed by comparing the two snapshots; there is no
separate patch file. A rename appears as a delete and an add.

## Configuration

```toml
[tools.update]
source = "https://github.com/FrozenYty/agent-workspace"
```

`source` is a Git URL or path accepted by `git ls-remote` and `git clone`; forks can set their
own URL. The tool stores no credentials and does not add a remote. Git's own authentication
mechanism applies if the source requires it; `GIT_TERMINAL_PROMPT=0` prevents interactive
prompts.

The update tool contributes a local, offline `check(ctx)` to the top-level gate: `VERSION` must
exist and be one stable-or-prerelease SemVer tag, and `[tools.update].source` must be non-empty.
That check never contacts the network, inspects tags or touches the cache.

## Versions and releases

- Release identity is an **annotated SemVer tag** `vMAJOR.MINOR.PATCH` or
  `vMAJOR.MINOR.PATCH-prerelease`; lightweight tags and non-SemVer tags are ignored.
- Pre-release tags participate in latest-version selection. SemVer precedence applies:
  `v0.2.0-rc.1 < v0.2.0`; pre-release identifiers compare numerically for numeric parts and
  lexically for alphanumeric parts. Build metadata (`+...`) is not part of a release tag in v1.
- `VERSION` contains the tag this workspace is based on, for example `v0.1.0`. It is copied
  with the template and is the only local version record.
- Only tagged commits are releases; untagged commits on `main` are not advertised.
- Publish a release by changing `VERSION`, passing the gates, committing, creating
  `git tag -a vX.Y.Z -m "..."`, and pushing the tag. GitHub Releases are optional and are not
  read by this tool.

The template is currently `v0.1.1`.

## Merge is Agent-owned

The tool stops after writing the cache. An Agent reads `update.toml`, compares `from/`, `to/`
and the local checkout, preserves instance-owned files, merges template-owned changes, runs
`check`/pytest, updates `VERSION` last, and commits with
`sync: agent-workspace@vX.Y.Z — ...`. The complete procedure and ownership table live in
[`docs/how-to/apply-template-update.md`](../../docs/how-to/apply-template-update.md).

For an owner using an AI assistant, the shortest prompt is: "Check for a template update and
apply it if appropriate; follow `docs/how-to/apply-template-update.md`."

No merge, conflict classification, ownership automation, `apply` or `plan` command exists in
this tool.

## Safety and failure

- `git ls-remote` does not add a remote or write the workspace's Git state.
- The two clones live only in `tmp/cache/update/`; their `.git` directories are removed before
  snapshots are exposed. Clone uses `--template=` and does not run repository hooks.
- No downloaded template code is executed. Snapshots are data for review.
- Invalid local `VERSION`, missing local tag, no release tags, a non-annotated tag, network
  failure, or a clone/commit mismatch produce an error and exit 2.
- `tmp/cache/update` is disposable and not backed up. Deleting it never changes what version
  the workspace is on; `VERSION` and git do.

## Troubleshooting

- `git is not available` or a `git ls-remote`/`git clone` failure: confirm `git --version`, network
  access, proxy and credentials for the source. The tool stores no token; Git's normal credential
  mechanism applies. `update status` reports the failure with exit 2 and does not write cache.
- `local version ... is not an annotated release tag at source`: when local is lower than latest,
  the base release cannot be cloned; check that `VERSION` names a released annotated tag. A local
  version above latest is reported as `local version is ahead` (exit 0) instead.
- Status says up to date, but your checkout differs from the template: only tagged commits are
  releases; untagged `main` work is not advertised. Do not edit `VERSION` to force an update.
- A download was interrupted or a target cache looks wrong: rerun `update download` (it stages
  first and replaces the target only on success) or run `tmp cache clean update` and retry.

## Check ownership

`python tools/tools.py check` runs this tool's local `check(ctx)` as part of its aggregate gate;
there is no user-facing `update check` command. The update gate is local only.

## Tests

Tests use local bare Git repositories with annotated tags as the upstream; they do not use the
network. They cover SemVer/prerelease ordering, latest selection, read-only status, target
layout, overwrite/failure preservation, snapshot contents and the local gate.
