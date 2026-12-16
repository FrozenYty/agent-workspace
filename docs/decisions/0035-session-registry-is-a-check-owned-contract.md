# 0035 — Session registry is a check-owned cross-area contract

- **Status:** Accepted
- **Date:** 2026-12-17
- **Supersedes:** 0002
- **Superseded by:** —

## Context

[ADR 0002](0002-state-is-a-closure.md) put the session ledger inside state's closure: state records,
the ledger, and the generated views. The kernel wrote one row on a session's first
`requires_session` command; state and other tools read it; state check reported `LEDGER-*`.
That mixed two different ownerships. The registry is a workspace-level fact used by state,
identity and memory and written by the kernel; it is not state's work truth and not a state area.
Moving its implementation into lib left no owner page or check surface; moving all of it into state
would force the kernel to depend on a tool or make every tool register separately.

Session/login registries in mature systems follow the same shape. Log-in records in
[utmp/wtmp](https://kernel.googlesource.com/pub/scm/docs/man-pages/man-pages/+/ca8a0bd25b46ff1bdc0af8683508abc44f043c86/man5/utmp.5)
are system-level facts written by login programs and read by tools, not an application's state;
[systemd-logind](https://man.freebsd.org/cgi/man.cgi?manpath=Debian+9.13.0&query=pam_systemd&sektion=8)
centralizes session registration in a dedicated manager; local agent session registries are
placed outside any single profile because sessions are machine facts
([open-agent-connect](https://github.com/openagentinternet/open-agent-connect/commit/249f6cfc0e8b5518a27755fa3cb182e43f1fbe1f)).

The workspace already names the owner for this situation: [ADR 0017](0017-check-owns-repository-contracts.md)
and [tool-design.md](../explanation/tool-design.md) put repository-level contracts that no single
tool owns under `tools/check/checks/`. The session registry is such a contract: it spans the kernel
writer, state records, identity leases and memory citations.

## Decision

- **State owns records, protocols and generated views.** It reads the workspace session registry
  to validate its `session` fields (`REF-1`), but the registry is not a state area and is not part
  of state's closure. ADR 0002 is superseded for its session-ledger clause and closure membership.
- **The registry is the workspace-wide roll of sessions that have performed a `requires_session`
  command.** `sessions.md` has no assistant column and one row per session on its first such
  command. A session that only reads, designs or writes tmp is not on the roll. The single file is
  the read surface; there is no `state sessions`, `check sessions`, root `sessions` command, new
  tool, per-session record or generated registry view.
- **`check` owns the cross-area registry contract and its report.** `tools/check/checks/session_registry.py`
  owns the `LEDGER` family: row shape, unique sessions, RFC 3339 `first_seen`, and nondecreasing
  order. `state check` no longer reports ledger problems; memory and identity check only their own
  session references. `check` reads the registry and never writes or locks it.
- **The kernel writes registrations.** The first `requires_session` command is intercepted before
  tool dispatch; the kernel appends the row through shared lib helpers. The writer's runtime lock is
  `tmp/cache/kernel/sessions.lock`; `tmp cache clean kernel` removes it. No lib or state cache owns
  the lock.
- **Append-only and ordered by `first_seen`.** Under the host lock, the kernel preserves the
  existing file prefix and appends the new row at the end. Rows are never sorted, reordered or
  rewritten; registering an existing session is a no-op; the file is written atomically.
  `first_seen` uses the workspace timestamp format; a row may not precede the last row. Clock
  rollback fails the command loudly; out-of-order backfill is not supported.
- **One implementation of format and invariants lives in lib.** `SESSION_ROWS`, `SESSION_ROW_RE`,
  reading, append guards and `session_ledger_problems` are shared helpers so the kernel writer and
  the check contract cannot drift into two parsers. The check tool owns the rule, report and owner
  page; lib does not claim ownership of the registry.
- **The registry is not part of a tool area.** `.agents/sessions.md` stays outside `.agents/state/`;
  the kernel writes it, check validates it, state/identity/memory read it. File classes list it as a
  shared core table, not a state record or generated view.

## Rationale

- A cross-area fact needs a cross-area owner. State would own a table it does not write; lib has no
  owner page or check surface; check exists precisely for repository contracts no single tool owns.
- Registration must precede any tool command. Kernel dispatch is the only place that sees every
  `requires_session` action; pushing it into tools duplicates registration and loses atomic order.
- Keeping the single row/order implementation in lib, with check owning the contract, avoids a
  second parser while preserving `check`'s ownership of the report. This matches how state uses
  shared parsing helpers for its own records.
- One file, one append, one lock is enough for a roll of `session` and `first_seen`. Per-session
  records and generated views would add machinery without a current fact that needs it.
- Reading the file is the smallest honest interface. A print command would be a second read surface
  for the same artifact; neither state nor check is the natural place for it.

## Consequences

- `state check` covers state records and views only; `check` is the gate that also reports
  `LEDGER-*`. `state sessions` is removed; e2e and tests read `.agents/sessions.md` directly.
- The lock is runtime output under `tmp/cache/kernel/`, the writer's owner key; it is untracked.
  A command waits up to five seconds for the lock and reports a workspace error if it cannot
  acquire it.
- Current rows in the new workspace remain the old-migration session and the current session;
  tmp-only and read-only sessions are absent by definition. No row is backfilled without evidence.
- No tool manifest, tool order, optional-tool policy or e2e tool list changes. `state` and `check`
  keep their names and order; only the owner of the ledger contract and the `sessions` command
  change.
- The registry grows forever; that is intended. The append-only history itself remains git's
  evidence, while `LEDGER` checks the current table.

## Revisit when

- the registry grows a lifecycle, liveness, leases or metadata that earns a dedicated session
  service/tool (the systemd-logind shape);
- users need querying or filtering beyond reading the file, which would justify a root read
  command;
- per-session records and a derived view become necessary, for example with cross-process
  liveness;
- the host exposes a durable authoritative session registry that makes this table redundant; or
- retention requires deleting rows.
