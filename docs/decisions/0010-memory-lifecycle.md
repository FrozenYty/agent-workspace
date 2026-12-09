# 0010 — Memory has a three-state lifecycle and a calendar review clock

- **Status:** Accepted
- **Date:** 2026-12-09
- **Supersedes:** —
- **Superseded by:** —

## Context

A memory can be unverified, verified, or retired. The old store tracked a `verified` date and
deleted entries; deletion loses the reason a claim stopped being current. The old review clock
mixed dates and timestamps, and a use counter never became trustworthy.

## Decision

Memory has three states and six events:

| State \ Event | verify | reverify | revise | use | retire | revive |
|---|---|---|---|---|---|---|
| candidate | verify → verified | ✗ | / | ✗ | retire → retired | ✗ |
| verified | ✗ | reverify → verified | revise → candidate | — | retire → retired | ✗ |
| retired | ✗ | ✗ | ✗ | ✗ | / | revive → candidate |

- `verify` and `reverify` write `verified_on` and `verified_by`; `revise` clears them and
  requires a `Former claim` line; `retire` writes `retired_on` and `retired_reason`; `revive`
  clears retirement and verification.
- Entries are never deleted. Retired is a status; the file stays in `entries/`.
- `use` changes no state: it appends a citation and is the only use signal.
- Due is derived: an active entry is due when `today >= (verified_on or H1 date) +
  [tools.memory].review_days`. Dates are local calendar days; the due day itself fails.
- Retired entries have no due.
- `review_days` and `max_entry_bytes` live in `[tools.memory]` config.

## Rationale

- Deletion would erase why a conclusion stopped being current; retired keeps it visible.
- Calendar days match the unit of review and avoid timezone-boundary ambiguity.
- The inclusive `>=` boundary makes a 30-day interval exactly 30 days, not 31.
- `use` is a citation, not a state; it cannot be derived from reading and must not pretend to
  be telemetry.

## Consequences

- `memory check` fails on a due entry; `memory reverify` resets the clock.
- `INDEX.md` and `RETIRED.md` are generated from statuses.
- A future timed system follows the same calendar-day, inclusive-boundary rule.

## Revisit when

- A memory needs a review unit finer than a day, or retirement must be reversible without
  re-verification.
