# update — template releases, notices and snapshots

`update` is a required tool with no area, no record protocol and no IDs. It reports whether
this workspace is based on an older template release, prints a cached reminder when a newer
release is known, and on explicit request downloads the two template snapshots an Agent needs
to merge an update. It never merges, applies, commits or touches workspace records.

The tool manifest declares `protocol = "none"`; an update is not a state record. Git tags,
`VERSION` and the `sync:` commit are the durable history. A notice cache is disposable data
under `tmp/cache/update/`.

## Commands

```text
python tools/tools.py update status
python tools/tools.py update download
python tools/tools.py update notice
```

`status` is strictly read-only. `notice` reads or refreshes only the small notice cache.
`download` writes the snapshot cache. All three write under `tmp/cache/update/` only when
they write at all; none changes tracked files, `VERSION`, `config.toml`, Git remotes or the
session registry. `notice` never downloads snapshots.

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
offline and deterministic. There is no `update check` command. `status` always queries live
and never writes the notice cache.

### `update notice`

A passive reminder for the Start step in `AGENTS.md`. It prints one stdout line only when a
newer release is known to exist:

```text
update: local version v0.4.0 -> v0.5.0; run `python tools/tools.py update status`
```

`(prerelease)` appears only when `to_version` is a prerelease; `->` is ASCII. Up to date, local
ahead, and disabled notice print nothing and exit 0. A failed check prints one stderr line and
exits 2; stdout stays empty:

```text
update: check failed (network error); will retry on next invocation; run `python tools/tools.py update status` for details
```

The parenthesised reason is a short category: `network error`, `network timeout`, `source
error`, `local version error`, `configuration error`. Raw git/network detail belongs to
`update status`. A failure writes no cache and never removes or replaces an existing cache;
the next invocation retries immediately. It never downloads, merges, changes `VERSION`, or
writes outside its cache. `update status` is the live diagnostic; `update download` is the
only downloader.

The cache is `tmp/cache/update/notice.toml`. It stores only successful check relations:

```toml
schema = 2
source = "https://github.com/FrozenYty/agent-workspace"
created_at = "2026-12-27T14:30:00+08:00"
from_version = "v0.4.0"
to_version = "v0.5.0"
releases = ["v0.5.0"]
```

| Field | Meaning |
|---|---|
| `schema` | Cache format; only `2` is accepted. Schema-1/error records are ignored and refreshed. |
| `source` | Source used for this check; must equal the current configured source. |
| `created_at` | When this successful check finished, an RFC 3339 host-offset timestamp. Drives TTL. |
| `from_version` | Local `VERSION` at check time. |
| `to_version` | Latest annotated release observed at check time. |
| `releases` | Releases crossed from `from_version` to `to_version`, ascending; empty when from >= to. |

`from_commit`, `to_commit`, compare URL, merge guide and changed files belong only to the
download bundle's `update.toml`; a notice never clones or merges snapshots. There is no error
record and no negative cache.

Reading uses the current local `VERSION`:

- `local == from_version`: **a known update wins**; when `from < to`, print it from cache even
  if the cache is older than the TTL or the source/network is unavailable. No network query;
- `local == from_version` and `from >= to`: a fresh cache is silent; a stale cache is refreshed;
- `local >= to_version`: silent without a network query (a fresh cache after syncing to the
  cached target stays valid); a stale cache is refreshed;
- `local < to_version` and `local != from_version`: refresh, because the checkout changed to
  an intermediate or older version;
- malformed, wrong-schema, other-source or legacy schema-1 cache: refresh; a future-dated cache
  is also refreshed unless it holds a known update (which prints regardless of age);
- a failed refresh prints the stderr failure hint and exits 2; it does not overwrite the old
  cache, and the next invocation retries immediately;
- local below latest but not an annotated upstream release: failure hint with `local version
  error`; `status` reports the detail.

`notice_ttl_hours` only decides when a cache **without a known update** is refreshed.
`tmp/cache/update/notice.toml` is disposable:
`tmp cache clean update` removes it with snapshot caches. No state record, "seen" flag or lock
is written.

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
- replaces an existing target release directory; other target release directories and any
  `notice.toml` are left alone;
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
notice = true
notice_ttl_hours = 24
notice_timeout_seconds = 10
git_timeout_seconds = 120
```

`source` is a Git URL or path accepted by `git ls-remote` and `git clone`; forks can set their
own URL. The tool stores no credentials and does not add a remote. Git's own authentication
mechanism applies if the source requires it; `GIT_TERMINAL_PROMPT=0` prevents interactive
prompts.

| Field | Type | Default | Meaning |
|---|---|---|---|
| `notice` | bool | `true` | Enable `update notice`; `false` performs no network query and writes no cache. |
| `notice_ttl_hours` | positive int | 24 | Refresh interval for a notice cache that does not hold a known update. |
| `notice_timeout_seconds` | positive int | 10 | Timeout for the notice's `git ls-remote`. |
| `git_timeout_seconds` | positive int | 120 | Timeout for `status` and `download` git operations. |

Defaults are in code for old configs missing the keys and are written explicitly in the
template `config.toml`. Notice invalid configuration makes no network or cache write and
prints the `configuration error` failure hint on stderr, exit 2. Invalid `git_timeout_seconds`
makes `status`/`download` fail with a usage error. No environment variable opts out; config is
the source of behavior.

The update tool contributes a local, offline `check(ctx)` to the top-level gate: `VERSION` must
exist and be one stable-or-prerelease SemVer tag; `[tools.update].source` must be non-empty;
`notice` must be a boolean; each of `notice_ttl_hours`, `notice_timeout_seconds` and
`git_timeout_seconds` must be a positive integer. That check never
contacts the network, inspects tags or touches either cache.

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

The template is currently `v0.5.0`.

## Merge is Agent-owned

The tool stops after writing the cache. An Agent reads `update.toml`, compares `from/`, `to/`
and the local checkout, preserves instance-owned files, merges template-owned changes, runs
`check`/pytest, updates `VERSION` last, and commits with
`sync: agent-workspace@vX.Y.Z — ...`. The complete procedure and ownership table live in
[`docs/how-to/apply-template-update.md`](../../docs/how-to/apply-template-update.md).

An ordinary session starts with the `update notice` reminder. If it prints an update, the
owner decides whether to inspect/apply it. If it prints `update: check failed (...)` on stderr
and exits 2, the Agent tells the owner the check failed (without claiming the checkout is up to
date) and continues the task; it does not run `update status` automatically. For an owner
using an AI assistant, the shortest prompt remains: "Check for a template update and apply it
if appropriate; follow `docs/how-to/apply-template-update.md`."

No merge, conflict classification, ownership automation, `apply` or `plan` command exists in
this tool. `notice` is not an apply path.

## Safety and failure

- `git ls-remote` does not add a remote or write the workspace's Git state.
- The two clones live only in `tmp/cache/update/`; their `.git` directories are removed before
  snapshots are exposed. Clone uses `--template=` and does not run repository hooks.
- No downloaded template code is executed. Snapshots are data for review.
- `notice` is advisory: a query/cache/config error prints one stderr failure hint and exits 2,
  writes no cache, and never blocks or fails `check`. Its timeout is bounded by
  `notice_timeout_seconds`.
- `status` and `download` keep explicit errors (exit 2) with details. Invalid local `VERSION`,
  missing local tag, no release tags, a non-annotated tag, network failure, or a clone/commit
  mismatch produce an error.
- `tmp/cache/update` is disposable and not backed up. Deleting it never changes what version
  the workspace is on; `VERSION` and git do.

## Troubleshooting

- `git is not available` or a `git ls-remote`/`git clone` failure: confirm `git --version`, network
  access, proxy and credentials for the source. The tool stores no token; Git's normal credential
  mechanism applies. `update status` reports the failure with exit 2 and does not write cache.
  `update notice` prints `update: check failed (<category>)` on stderr, exits 2, writes no
  cache, and retries on the next invocation.
- `update notice` printed nothing although a release exists: it may be disabled
  (`notice = false`) or a fresh cache says there is no known update. Run `update status` for
  the live answer. A known cached update is never hidden by TTL or a failed refresh.
- `update notice` printed `check failed`: run `update status` for the raw reason. The failure
  is not cached; fixing the cause and invoking the command again retries immediately.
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
layout, overwrite/failure preservation, snapshot contents, success-only notice cache shape,
sticky known updates, TTL refresh, failure hints/no cache/retry, legacy/corrupt/source-mismatched
cache, configuration validation, timeout plumbing and the local gate.
