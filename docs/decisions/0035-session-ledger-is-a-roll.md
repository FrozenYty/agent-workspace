# 0035 — Session ledger is a roll of required-session actors

- **Status:** Accepted
- **Date:** 2026-12-16
- **Supersedes:** 0002
- **Superseded by:** —

## Context

[ADR 0002](0002-state-is-a-closure.md) described the session ledger as the list of every session
ever seen and required it to be append-only. The implementation did neither. The kernel wrote a
row only on a session's first `requires_session` command, so a session that only added tmp files,
read state, or designed was never registered. The writer also read the whole table, sorted rows by
session id, and rewrote the file with no lock: concurrent first commands could overwrite a row, and
the row order was session-id order rather than `first_seen` order.

The owner kept the narrower meaning. The ledger is a roll-call of sessions that performed
session-required work; tmp-only and read-only sessions do not belong on it. The fix is to make the
write contract honest: one file, a real append under a lock, and rows in `first_seen` order.

## Decision

- State remains the closure described in ADR 0002: records in `entries/`, the session ledger, and
  the two generated views. This ADR replaces 0002's session-ledger membership and write contract.
  The ledger is shared lib/kernel state, not a state-owned area: the kernel writes it, and state
  and other tools read it.
- `.agents/sessions.md` is the workspace-wide roll of sessions that have performed a
  `requires_session` command. The kernel writes one row per session on the first such command. A
  session that only reads, designs, or adds tmp files is not registered. A session id is the host's
  authoritative value, used verbatim. There is no assistant column and no per-session record or
  generated view.
- Rows are appended in `first_seen` order. The kernel takes the host exclusive lock at
  `tmp/cache/lib/sessions.lock`, reads the existing rows, and appends the new row at the end of
  the file. Existing text is preserved; rows are never sorted, reordered or rewritten. The file is
  written atomically. Registering an existing session is a no-op.
- `first_seen` uses the one workspace timestamp format. A new row may not precede the last row:
  registration fails loudly when the host clock would move `first_seen` backwards. Out-of-order
  backfill is not supported; there is no silent reorder.
- `state check` owns the `LEDGER` rules: row shape, unique sessions, RFC 3339 `first_seen`, and
  nondecreasing order. The kernel writes the ledger; state reads it and never writes it.

## Rationale

- A roll-call names the actors who need a durable state identity. A session that only reads or
  leaves disposable tmp files does not; registering it would make the ledger a presence log rather
  than a roll of work.
- One table is enough for a roll-call. Per-session records, a generated view and a second writer
  would add surface without adding a fact.
- A lock plus an append makes the existing "append-only" claim true. Sorting by session id turned a
  human roll into an opaque order and rewrote rows on every registration.
- The ledger is a public lib service used by state, identity, memory and other tools; its runtime
  lock belongs to the `lib` owner key, not to the state tool's cache.
- Failing on a backwards clock keeps both promises, append-only and time order, instead of
  rewriting history or silently accepting an out-of-order row.

## Consequences

- In the current new workspace the roll contains the old-migration session and the current
  session; tmp-only sessions are absent by definition. No row is backfilled without evidence.
- The lock file is runtime output under `tmp/cache/lib/`, the shared lib owner key; it is untracked
  and `tmp cache clean lib` removes it. A command waits up to five seconds for the lock and reports
  a workspace error when it cannot acquire it.
- Rows with equal `first_seen` keep append order. Timestamps from different offsets are compared
  as instants, not as display strings.
- The ledger has no generated view, no per-session files and no new command.

## Revisit when

- the owner decides that read-only or design sessions must appear on the roll; that needs an
  explicit registration or harness hook, not a silent write in read-only commands;
- the host exposes a durable authoritative session registry that makes the ledger redundant;
- retention requires deleting rows; or
- concurrent writers or more per-session facts make one file insufficient.
