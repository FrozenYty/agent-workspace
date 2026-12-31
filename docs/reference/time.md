# Time — one timestamp format

Every instant in the workspace is written one way:

```text
2026-12-14T17:59:37+08:00
```

`T` separates the date and time, seconds are always present, and the offset is explicit. The host
offset is produced, so a reader sees local time without converting; the offset also states the exact
instant for a parser.

## Where it applies

| Surface | Form |
|---|---|
| record fields and event lines | the same RFC 3339 timestamp |
| session registry `first_seen` | the same |
| identity tenure `at` | the same; display, audit, history-window and global-history sort data, never a cross-record state-transition order; within one TEN record, line order is authoritative |
| generated state/identity views | the same, rendered by `view_stamp` |
| `tmp/index.md` `Created` | the same, rendered from the ID's UTC stamp |
| memory dates, ADR dates, directory names | `YYYY-MM-DD` only |
| record IDs | `PREFIX` + compact UTC `YYYYMMDDTHHMMSSZ` + suffix |

## Accepted and rejected

The parsers accept `Z`, any `±HH:MM` offset, and legacy fractional seconds. Writers emit whole
seconds; views truncate legacy fractions. They reject a space separator, minute precision, a date
without a time, and a timestamp without an offset. Ordering within a second belongs to the ID, not to
the timestamp; [ids.md](ids.md) owns that rule. Identity's global history projection also uses
`at` as its primary key because role events have no event IDs: events sort by `at`, then TEN ID,
then event line order. A TEN record's own line order remains authoritative and its `at` values
cannot decrease.

The session registry is appended in `first_seen` order; equal seconds keep append order. Because rows
are never reordered, a new `first_seen` may not precede the last row. Registration fails rather
than moving time backwards; out-of-order backfill is not supported.

## The boundary

Inside the workspace, timestamps stay in the host offset. A boundary that exchanges them with
another system converts to UTC `Z` there; storage does not pre-pay for an exchange that may never
happen. If a second timezone, an external API, future events or DST scheduling appears, this page
and ADR 0021 are the places to revisit.

## The helpers

| Helper | Use |
|---|---|
| `lib.now_stamp()` | write a new instant |
| `lib.parse_stamp(value)` | parse one instant; raises on a non-timestamp |
| `lib.view_stamp(value)` | render a stored instant in a generated view |
| `lib.view_id_stamp(id)` | render the UTC stamp embedded in an ID |
| `lib.stamp_sort_key(value)` | sort a stored instant; an invalid value sorts last |
| `lib.date_of(value)` | take the local date of an instant |

`host.clock.now_local()` is the single clock source; `lib.now_stamp()` is the writer every tool
calls. No tool formats time itself.

## Why this shape

RFC 3339 is a profile of ISO 8601 built for Internet timestamps: it requires a stated offset, and its
authors kept human readability as a design goal. The W3C timezone note recommends UTC for values
exchanged across offsets; this workspace is a single-machine audit of past events, where the offset
is fixed and the reader is a person. Git stores an instant plus an offset for the same reason: the
offset does not change the instant, it makes the display possible.

## Revisit when

- a second timezone or an external API appears;
- future events or DST scheduling appear;
- sub-second precision or string sorting of timestamps is required.
