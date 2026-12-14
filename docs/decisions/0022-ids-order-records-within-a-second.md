# 0022 — IDs order records within a second

- **Status:** Accepted
- **Date:** 2026-12-14
- **Supersedes:** 0021
- **Superseded by:** —

## Context

Records within one second used a random four-character suffix, so two records created in the same
second could sort in either order. The timestamp cannot repair that: RFC 3339 strings sort only with
the same offset and the same fractional digits, and a pending handoff has no creation timestamp at
all. ADR 0021 kept microseconds in an identity lease's `at` so leases could be ordered; that made one
field different from every other timestamp.

## Decision

An ID is the ordering key. Its four-character suffix is a fixed-width Crockford Base32 number that is
allocated **before the record is written**: the new suffix is uniformly random inside
`[max + 1, min(max + 4096, 1048575)]` for the same UTC second in the same record directory. The
first suffix of a second is drawn from `[0, 4095]`, leaving headroom for later records. Allocation
raises when a second's suffix space is exhausted; it never moves the timestamp into the future.
IDs keep their existing shape, `PREFIX + YYYYMMDDTHHMMSSZ + 4`; timestamps return to whole seconds,
and every ordering decision (latest pending handoff, latest identity lease, newest scratch entry)
reads the ID. A batch uses `IdAllocator` so candidates reserved before their files exist are still
ordered.

## Rationale

- The only moment an ID can change without rewriting references is before its file is written; a
  post-hoc repair would have to rename IDs or add a second order.
- Bounded random keeps the suffix random without letting the first record of a second land near the
  top and strand the next one. Full-range uniform randomness can exhaust a second immediately.
- Crockford Base32 is fixed-width and ordered, so string order equals numeric order and the format
  stays human-transcribable.
- The existing history has no same-second group, so this changes no record; the gate makes future
  order true rather than repairing the past.
- ADR 0021's lease microseconds were a workaround for the missing order. The gate removes the need:
  timestamps stay whole seconds and lease ordering reads the ID.

## Consequences

- `lib.new_id` performs the gate; `lib.IdAllocator` reserves candidates for a batch. Every tool that
  creates a record must use one of them.
- New suffixes are random inside the window above the current maximum; they are no longer uniform
  over the whole 20-bit space. A suffix is an ordering key, not a secret.
- The four-character space supports up to 256 records per second with the window; exhaustion is a
  clear error, not a silent fallback.
- Generated views order by ID; identity leases and views sort by ID, not by `at`.
- Timestamps are whole seconds again; legacy fractional lease values remain parseable and display
  truncated.

## Revisit when

- a second needs more than a few hundred records, making the four-character space or the window too
  small;
- a tool creates records outside `lib.new_id`/`IdAllocator`, which the read-only audit must report;
- the ID shape itself is allowed to change, which would make a longer suffix or a monotonic counter
  possible.
