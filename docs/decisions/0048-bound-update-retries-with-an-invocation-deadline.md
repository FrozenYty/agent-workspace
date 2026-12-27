# 0048 — Bound update retries with an invocation deadline

- **Status:** Accepted
- **Date:** 2026-12-27
- **Supersedes:** —
- **Superseded by:** —

> Amends the update timing clauses of [ADR 0046](0046-add-a-cached-update-notice.md) and the
> update configuration/output description in [ADR 0047](0047-adopt-a-tool-output-contract.md):
> per-attempt timeouts stay per attempt, retries are bounded by a shared invocation deadline,
> and two config fields are added (`max_retries`, `total_timeout_seconds`). The output contract
> itself is unchanged.

## Context

The v0.5.0 update notice is honest but not resilient: one transient `git ls-remote` or clone
failure ends the invocation immediately. The owner asked for configurable retries. A retry
that reuses the full per-attempt timeout can multiply the session wait:
`(1 + max_retries) × timeout + pauses` — by default with a 120 s status/clone timeout that is
241 s, and a download can wait ~12 minutes when every network operation times out. A hard
10 s retry timeout was rejected: it is arbitrary, can starve a legitimate slow retry, and
still does not bound a high retry count.

The design needs two separate promises: a per-attempt timeout (how long one try may take) and
one total ceiling (how long the session may wait for this invocation's network work). DSH's
timeout layer uses the same composition: an outer deadline covers the whole operation and an
inner timeout covers each attempt; its image uploads likewise use a per-image deadline over
all attempts. Google API retry uses a deadline as the maximum time a method may block; curl
uses `--retry-max-time` for retries.

## Decision

Add two fields to `[tools.update]`, in this order after the existing fields:

```toml
max_retries = 1
total_timeout_seconds = 360
```

- `max_retries` (integer 0..10, default 1): maximum **extra** attempts after the first per
  network operation; 0 disables retries. Actual attempts may be fewer when the deadline runs
  out. This aligns with DSH `maxRetries` semantics.
- `total_timeout_seconds` (positive integer, default 360): hard wall-clock ceiling for all
  network work in one update invocation (`notice`, `status` or `download`), including first
  attempts, retries, 1 s pauses and all download network operations.
- Existing `notice_timeout_seconds` (10) and `git_timeout_seconds` (120) remain per-attempt
  timeouts: notice `ls-remote` attempts and status/download network attempts respectively.
- Each network operation gets up to `1 + max_retries` attempts. Every failed attempt —
  including `TimeoutExpired` — is eligible; there is no fast/slow or transient allowlist.
  A fixed 1 s pause precedes each retry. Retries are silent.
- Each attempt's timeout is `min(per-attempt timeout, remaining total budget)`. All network
  operations in one invocation share the same deadline (download: `ls-remote` + each clone +
  all their retries). A full timeout can be retried only while another attempt fits the
  remaining budget; when the deadline is exhausted the command stops.
- Deadline exhaustion fails through the existing error contract: a `lib.UsageError`
  (`network operation timed out after <N>s`); notice maps it to `network timeout` stderr/exit 2
  and writes no cache; status/download report stderr/exit 2. No new output class or cache field.
- Clone retries clean the partial destination before retrying; a successful first clone is
  kept; commit/VERSION validation happens once after a successful clone and is not retried.
  Local git operations, config/cache errors and `git` unavailable are not retried.
- `notice_retry_minutes` stays removed/ignored. No fallback channels, multi-channel switching
  or provider `Retry-After` machinery is added.

Field order is scope order: remote (`source`) → notice enable/lifetime → per-attempt timeouts
(notice then git) → cross-cutting retry count → outer ceiling. Existing names/order remain
unchanged so old configs, docs and tests read the same way.

## Rationale

- One explicit promise: one update invocation never spends more than
  `total_timeout_seconds` on network work, whatever `max_retries` is configured to.
  Default 360 s equals the old download worst case (`ls-remote` 120 + two clones 120), so
  retries only use slack and never raise the old ~6 min worst case toward ~12 min.
- Per-attempt timeouts remain full and meaningful; timeout is a retryable failure; retry
  count is configurable. No short retry timeout, no error taxonomy, no backoff/jitter config.
- Network operations here are read-only/idempotent, single-owner and low-frequency; unlike
  DSH's billed model requests, they need no durable retry events, eligible-code table,
  provider backoff or unlimited mode.
- Worst-case default with `max_retries = 1`: notice ~21 s; status ~241 s; each clone ~241 s;
  download bounded by 360 s. `max_retries = 0` disables retries; deadline still applies.

## Consequences

- Retries can extend a notice check from 10 s to ~21 s, a status check from 120 s to ~241 s or
  a download from its baseline up to 360 s; all-fail is rare and every extension is bounded by
  the shared deadline. Raising `max_retries` does not raise the total ceiling.
- `max_retries` is a cap, not a guarantee of attempts: slow failures/prior operations can
  consume the deadline and leave fewer attempts. Docs state this.
- Config invalid values fail offline `check`; notice reports `configuration error`; status/
  download fail as usage errors. Old configs without the new keys use code defaults.
- Tests cover retry count, timeout-as-attempt, deadline exhaustion, shared download budget,
  partial-clone cleanup, validation-not-retried and config validation, using a fake clock and
  local bare repositories (no network).

## Revisit when

- Real use shows transient failures still lose notices or downloads often enough to justify
  another attempt or a fallback channel; or the default 360 s ceiling proves too long/short.
- DSH's retry semantics or our invocation boundaries change enough that the shared-deadline
  model no longer fits.
- A future `update plan`/apply path introduces longer local or network work that needs its own
  budget.
