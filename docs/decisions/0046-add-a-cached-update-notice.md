# 0046 — Add a cached update notice

- **Status:** Accepted
- **Date:** 2026-12-27
- **Supersedes:** —
- **Superseded by:** —

> Amended by [ADR 0047](0047-adopt-a-tool-output-contract.md): the accepted notice reliability
> revision replaces the error-record cache, `result` field, `notice_retry_minutes` and silent
> failure described below. `update notice` now caches only successful observations in a
> schema-2 cache; a failed check writes nothing, leaves any existing cache untouched, prints
> one `update: check failed (<category>)` line on stderr and exits 2; a known update prints
> from cache regardless of TTL until the local version changes; `notice = false` stays silent
> exit 0. The command, timeout and Start-reminder boundaries remain; the current contract is
> in ADR 0047 and `tools/update/README.md`.
>
> Amended by [ADR 0048](0048-bound-update-retries-with-an-invocation-deadline.md): update network
> retries and one shared invocation deadline add `max_retries` and `total_timeout_seconds` to
> `[tools.update]`; per-attempt timeouts stay per attempt. The output contract, notice cache and
> Start reminder are unchanged. The current retry and timing contract is in ADR 0048 and
> `tools/update/README.md`.
>
> Amended by [ADR 0049](0049-explicit-startup-order.md): the Start-reminder clause is amended.
> `update notice` is now startup step 50 in the generated `startup` view, and its response rules
> live in `tools/update/README.md` `## Start`; the statement above that the Start reminder is
> unchanged no longer describes the current Start contract. The rest of this historical record,
> including the notice cache and retry timing, stands.

## Context

Template releases are announced only through `VERSION`, tags and a manual `update status`
query. An owner working with an agent has no passive signal that a newer template exists. The
obvious auto-check at session start is too slow and too fragile to put inside the offline
`check` gate: `check` takes about 0.8 s and must produce the same verdict offline, while
`git ls-remote --tags` took about 6.2 s on this host and was intermittently flaky over HTTPS.
`update status` must stay a live, read-only diagnostic; `check` must stay local and
deterministic; automatic download or merge would bypass the owner's decision and the
Agent-owned merge in [ADR 0041](0041-template-releases-use-annotated-semver-tags-and-agent-merged-snapshots.md).

This ADR adds a passive, cached reminder and makes its timing explicit. It amends ADR 0041's
clauses that only `download` writes update cache and that the tool has only `status` and
`download`: `notice` also writes a disposable cache, under the same `tmp/cache/update/`.
Nothing else about release identity, snapshots, merge ownership or `check` changes.

## Decision

### 1. `update notice` is a passive, best-effort command

- Command path `update notice`, no arguments; manifest `mutates = true`,
  `requires_session = false`; protocol remains `none`.
- It makes at most one `git ls-remote --tags` query when its cache is missing/stale, with a
  short notice timeout. A fresh cache is answered locally.
- One stdout line only when an update is known to exist:

  ```text
  update: local version v0.3.0 -> v0.4.0 (prerelease); run `python tools/tools.py update status`
  ```

  The `update:` prefix and `local version ... -> ...` wording follow existing workspace tool
  prefixes and this tool's download/no-op vocabulary; `->` stays ASCII in both templates.
  `(prerelease)` appears only when `to_version` is a prerelease.
- Up to date, local ahead, disabled, malformed local `VERSION` and every check/network failure
  print nothing and exit 0. It never downloads snapshots, never changes `VERSION`/config/
  records and never runs from `check`. `update status` remains the live diagnostic (exit 2
  on failure with details); `update download` remains the only snapshot downloader.

### 2. The notice cache is a compact from/to record

`tmp/cache/update/notice.toml` uses `update.toml`'s vocabulary:

```toml
schema = 1
source = "https://github.com/FrozenYty/agent-workspace"
created_at = "2026-12-27T14:30:00+08:00"
result = "ok"
from_version = "v0.3.0"
to_version = "v0.4.0"
releases = ["v0.4.0"]
```

`from_version` is the local `VERSION` at check time, `to_version` the latest annotated
release then, and `releases` the releases crossed (the same meaning as `update.toml`).
`from_commit`/`to_commit`, compare URL, merge guide and changed files stay only in
`update.toml`: a notice never clones or merges snapshots. Locks, snapshots and generated
views are untouched.

`result = "error"` records a failed attempt with only `schema`, `source`, `created_at`,
`result`; it has no version fields and cannot be mistaken for an up-to-date result. A
successful refresh overwrites it; an expired success record is overwritten by a failure.
The cache is disposable; `tmp cache clean update` removes it with snapshots; no state
record, area, prefix or "seen" marker is added.

Reading uses the current local `VERSION`:

- `local == from_version`: use the cached relation; print when `from < to`;
- `local >= to_version`: silent without a query (a fresh cache after syncing to the target
  is already valid);
- `local < to_version` and `local != from_version`: refresh, because the local checkout
  changed to an intermediate or older version;
- invalid/malformed cache, mismatched source/schema, future or expired `created_at`: refresh;
- local below latest but not an upstream annotated release: silent error record; `status`
  reports the error.

This follows the failure lesson from external update checks: never write a fabricated
latest/up-to-date value on failure. [azdo-cli](https://github.com/alkampfergit/azdo-cli/blob/c03fd7bcbe3aeb009a7119afa1427c98d2e4e5f1/specs/022-version-update-check/data-model.md)
advances its cache timestamp only on success; a
[Composio PR](https://github.com/ComposioHQ/composio/pull/3978) fixed failed-fetch cache
poisoning by making latest optional and recording a check state.

### 3. Timing is explicit configuration

`config.toml` `[tools.update]` gains, all positive integers except the boolean:

| Field | Default | Meaning |
|---|---|---|
| `notice` | `true` | Enable the notice; `false` means no network and no cache write. |
| `notice_ttl_hours` | 24 | Lifetime of `result = "ok"` records. |
| `notice_retry_minutes` | 60 | Minimum wait after `result = "error"` before retrying. |
| `notice_timeout_seconds` | 10 | `git ls-remote` timeout for `notice`. |
| `git_timeout_seconds` | 120 | Git timeout for `status` and `download` (replaces the fixed 120 s). |

Defaults live in code and are written explicitly in the template config; old configs
missing the keys still work. `check(ctx)` validates all fields offline and reports invalid
values. Notice invalid configuration fails safe (silent, no network/cache); invalid
`git_timeout_seconds` makes status/download fail with a usage error. No environment
variable controls this behavior; config is the single source.

### 4. Start instruction, not a gate

`AGENTS.md` Start asks the agent to run `update notice` once for the session, best-effort.
If it prints an update, the agent tells the owner and asks whether to inspect or apply it;
the agent does not download/merge without the owner's decision. The reminder is portable
across harnesses and depends on the agent following AGENTS; a harness-level injection (for
example a DSH plugin) is an optional future adapter, not core template behavior. There is
no `update plan`, auto-download, auto-apply, GitHub API, token or durable "notified" state.

## Rationale

- The owner gets a reminder at the next ordinary agent session without adding a network
  dependency or nondeterminism to `check`, and without making every Start pay the query
  cost: a fresh cache is local, a failed query is throttled.
- Reusing `from_version`/`to_version`/`releases` and `schema`/`source`/`created_at` from
  `update.toml` keeps one tool vocabulary; `result` is the only new field, needed because a
  failed attempt has no valid from/to relation.
- Caching the observed from/to relation instead of a verdict prevents cache poisoning and
  makes the cached state directly readable and reviewable. The cost is one refresh after an
  intermediate-version sync; syncing to the cached target version needs no query.
- Explicit TTL/retry/timeout settings match the workspace's config-first design
  (`history_days`, `review_days`, `max_entry_bytes`): behavior is visible and tunable rather
  than hidden in constants. Defaults preserve a safe, quiet first session.
- The reminder repeats while an update exists; no "seen" state or once-per-interval
  suppression is needed, since the owner has not acted yet. This avoids the limitation
  discussed in [update-notifier #209](https://github.com/sindresorhus/update-notifier/issues/209)
  while keeping the cache disposable.

## Consequences

- `update` has a third command and a new disposable cache file; `check` gains local
  validation of five config fields; `status`/`download` now honor `git_timeout_seconds`.
- First Start after a release/cache expiry or error-retry expiry may wait up to
  `notice_timeout_seconds` for one tag query; all other Starts with a fresh cache are
  local. `status` remains the way to force an immediate live check; `tmp cache clean update`
  clears the notice cache with snapshots.
- Notification depends on an agent reading AGENTS; it is not an OS/daemon notification.
  Users who want no unsolicited network set `notice = false`.
- Tests stay offline: local bare repositories cover fresh cache, TTL/retry, local-version
  changes, prerelease, error throttling, corrupt/mismatched cache, config validation, output
  and timeout plumbing.
- `update plan` and auto-apply remain unimplemented; a future plan can reuse `update.toml`.

## Revisit when

- first-Start query latency or flaky networks make a background refresh necessary;
- a harness adapter can inject a reminder at session start without depending on AGENTS;
- release notes or changed-area summaries must appear in the notice;
- multiple concurrent writers need a shared lock, or a durable "seen"/snooze policy is asked
  for;
- a read-only `update plan` is justified by real merge mistakes.
