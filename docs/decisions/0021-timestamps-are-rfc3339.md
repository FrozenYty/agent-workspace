# 0021 — Timestamps are RFC 3339 with the host offset

- **Status:** Accepted
- **Date:** 2026-12-14
- **Supersedes:** —
- **Superseded by:** 0022 (the lease fractional-second exception only)

## Context

Generated views rendered timestamps as `2026-12-14 18:00` (space separator, minutes, no offset),
`tmp/index.md` as `2026-12-14T17:55+08:00`, state events as `2026-12-14T17:59:37+08:00`, and
identity leases with microseconds. The same instant had several spellings; a view without an offset
could not be read authoritatively, and each tool formatted time itself.

## Decision

One timestamp format is used for every instant: RFC 3339 extended, `T` separator, seconds, explicit
offset, produced in the host offset — `2026-12-14T17:59:37+08:00`. Storage and generated views use
the same spelling; only a record ID's embedded UTC stamp is converted to the host offset for
display. An identity lease's `at` is the one fractional-second exception, because leases are ordered
by it and several can share one second; parsers accept the fraction and views truncate it to seconds.
Everything else is second-precision. Parsers accept `Z` and any offset; dates stay `YYYY-MM-DD`;
IDs keep their compact UTC stamp. A boundary that exchanges timestamps outside the workspace converts
to UTC `Z`.

## Rationale

- RFC 3339 defines an offset as a stated relationship to UTC, so a local spelling is as authoritative
  as `Z` for an instant.
- The workspace is a single-machine, single-timezone audit trail of past events. The W3C note
  recommends UTC storage for systems that exchange values across offsets; here the offset is fixed
  and the reader is a person on the same machine.
- One spelling removes a conversion layer: a stored record and its view are the same string, and the
  value is readable without adding eight hours.
- The alternatives were considered: UTC storage with local views (two spellings, mixed history, a
  conversion layer), UTC everywhere (readable only after mental arithmetic), localized display with
  hidden UTC (two truths), and RFC 9557 zone annotations (a new parser for a zone that never
  changes).

## Consequences

- `lib.now_stamp`, `lib.parse_stamp`, `lib.view_stamp`, `lib.view_id_stamp` and `lib.date_of` are the
  only time entry points; `view_time`, `view_id_time` and per-tool `strftime` calls are gone.
- Generated views and `tmp/index.md` show `T` plus seconds plus offset; record events and
  `resolved_at` keep the same spelling.
- Existing records are not rewritten: legacy `+08:00` values are already compliant, and legacy lease
  microseconds are accepted and displayed truncated to seconds.
- New identity leases keep microseconds for ordering; every other writer emits seconds, and views
  never show a fraction.

## Revisit when

- a second timezone or an external API appears, making UTC storage or a `Z` exchange form the better
  default;
- future events or DST scheduling appear, which RFC 9557 (`[Asia/Shanghai]`) or a zoned instant type
  would serve;
- a timestamp needs sub-second precision or string sorting, which the seconds-plus-offset form does
  not promise.
