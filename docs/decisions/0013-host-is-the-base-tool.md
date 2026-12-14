# 0013 — Host is the base tool

- **Status:** Accepted
- **Date:** 2026-12-10
- **Supersedes:** —
- **Superseded by:** —

## Context

`lib.py` had become the de facto host: it read the session environment, the
clock, the workspace root and the atomic-write implementation, while also
holding record formats, identifiers and errors. The environment had no name,
no contract and no tests of its own, so every tool depended on a mixed
library.

## Decision

The host is a tool with one job: expose environment ports.

- `tools/host/` is the base tool; it imports the standard library only.
- Its ports are `fs`, `clock`, `env` and `session`.
- `lock` is an advisory extension, not a base requirement.
- `host check` prints one table with `status`, `kind`, `operation` and
  `detail`; base failures fail, extension failures warn.
- The kernel builds one `Host` and puts it on the tool context.
- `lib` depends on the host; the host never depends on `lib` or a tool.
- The host knows no state kind, memory entry, tmp kind or identity.

## Rationale

- The closest thing to the machine must be the smallest and most stable
  layer; a mixed library cannot be replaced or faked.
- Ports are concrete operations, not a capability dictionary; an unavailable
  operation is reported by name.
- Atomic replacement protects a file, not a read-modify-write transaction;
  the advisory lock is a separate extension.
- A single startup-built host avoids runtime environment resolution and keeps
  tests independent of the real machine.

## Consequences

- `tools/host/` is the only module allowed to read the session environment,
  the system clock and the filesystem's atomic replace primitive.
- `lib` keeps record format, identifiers, views and errors.
- `python tools/tools.py check` includes host base failures; `python tools/tools.py host check`
  reports the full table.
- New host capability arrives as a named port or extension, never as a
  boolean capability.

## Revisit when

- A tool needs an environment operation that the four base ports cannot
  express, or the advisory lock becomes a correctness requirement.
