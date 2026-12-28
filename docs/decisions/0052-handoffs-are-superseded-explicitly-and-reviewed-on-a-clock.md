# 0052 — Handoffs are superseded explicitly and reviewed on a clock

- **Status:** Accepted
- **Date:** 2026-12-28
- **Supersedes:** —
- **Superseded by:** —

> Amends the handoff lifecycle and "no automatic supersession" clauses of
> [ADR 0038](0038-task-and-handoff-are-independent-protocols.md): a current handoff can be closed by
> a `supersede` terminal event when a replacement is written, and a current handoff outside the
> review window fails `state check`. The task/handoff independence, receipts and explicit closure
> remain as decided there.

## Context

[ADR 0038](0038-task-and-handoff-are-independent-protocols.md) made handoffs independent of tasks
and left retirement explicit. Its revisit clause anticipated the consequence: current handoffs can
accumulate when nobody closes them. A release checkpoint with no successor action stays `pending`;
the next session reads it as current even though it describes an earlier state; and after a week
the current view is a list of equally authoritative-looking notes with no way to tell an active
continuation from an abandoned one.

Two gaps cause this without being protocol defects:

1. **Replacement had no event.** Retiring an obsolete handoff with a free-text reason such as
   "superseded by HND…" worked, but the replacement relation was prose. `state check` could not
   verify it, `history` did not distinguish a replaced handoff from one closed for another reason,
   and writing a new handoff never expressed which current heads it replaced.
2. **Age was invisible.** A handoff ID carries its creation time, but no rule gave that time
   meaning. The only way to notice a stale current handoff was for a reader to compare dates and
   remember to act. A check that cannot fail leaves the cleanup policy as a wish.

The opposite repairs are tempting and wrong for this workspace. Automatic expiry would remove
unread but still needed continuations without an actor, reason or event, and would make currentness
depend on a clock instead of the record. Letting each new handoff retire every old pending one
would erase independent parallel branches, which ADR 0038 deliberately preserved. Adding a
`stale` state would turn a derived observation into a state that a scheduler or a reader must
write; it would need its own transition and event, while the actual events are still "a session
closed this" or "a new handoff replaced this".

## Decision

### A replacement is a `supersede` event

The handoff states remain `pending`, `acknowledged` and `retired`. `acknowledge` and `retire`
keep their meanings. A third event, `supersede`, is a terminal event for a current handoff:

- from `pending` or `acknowledged`, `supersede(target)` moves this handoff to `retired` and sets
  `resolved_at` to the event time;
- the event text is the ID of the new handoff that replaces it, for example
  `[session-…] supersede: HND…`;
- `retired` accepts no further receipt, retirement or supersession. A retired handoff has exactly
  one terminal event, either `retire` or `supersede`, and it is the last event in the block;
- receipts recorded before the terminal event remain evidence; the target must be an existing
  handoff, cannot be this handoff itself, and must have a later ID;
- the superseded handoff's terminal event is the single home of the replacement relation. The new
  handoff gets no `supersedes` field, no link, and no task relation; its ID appears in the old
  record's event and in the new record's ID and timestamp.

The event is not a new state, field, protocol or view. `retire` still records closure for any
reason; `supersede` records that a later checkpoint took this one's place.

### `handoff new --supersedes` is the only writer of that event

`handoff new --title …` gains a repeatable `--supersedes HND…` option. One invocation:

1. validates every named target before writing anything: the ID is well formed and not repeated,
   the handoff exists, it is `pending` or `acknowledged`, and its ID is earlier than the new
   handoff's ID;
2. creates the new handoff as `pending` with the calling session as `written_by`;
3. appends one `supersede: <new-id>` event to each named target and sets that target to `retired`
   with `resolved_at` equal to the event time;
4. folds the views.

All of this runs under the existing state write lock. A refused target leaves no partial write;
two concurrent replacements of the same handoff cannot both succeed. Unnamed current handoffs are
untouched: several independent continuation heads can coexist, and a new handoff never silently
closes a branch it did not name. There is no standalone `supersede` command and no automatic
supersession.

Because `supersede` is emitted by `new` rather than being a command of its own, the handoff manifest
declares `emits = ["supersede"]` on `new`; the STM check accepts an event column that names a
command, a declared emitted event or a subscribed event, and requires every declared emitted event
to appear as a column. The event verb remains in the protocol module's `EVENT_VERBS`, and the
manifest mapping is what lets the matrix name the event truthfully.

### A current handoff is reviewed on a clock

`[tools.state].handoff_review_days` (template default `7`) sets the review window for current
handoffs. Age is measured from the handoff ID's UTC time to the tool's current time. The handoff
ID must have the HND shape and a parseable UTC timestamp (`ID-1` otherwise), and the setting must be
a positive integer (`DECL-1` otherwise), so a malformed record or an invalid value cannot silently
bypass the clock. The protocol exports `config_problems(engine)` for that setting check, which the
state engine calls once per protocol even when no records exist.

- A `pending` or `acknowledged` handoff that is at least `handoff_review_days` old makes
  `state check` report `BEHAVE-4` and return 1, naming the age, the limit and the two remedies:
  retire it or supersede it with a fresh handoff.
- `acknowledge` is a receipt, not a review, and does not reset the clock. Keeping a line current
  means writing a fresh checkpoint against today's evidence and superseding the old one.
- Explicit `retire` or `supersede` resolves the problem. The check never retires anything, and
  there is no `stale` state, extra phase step or scheduler; the existing aggregate `check` at
  Startup 30 and Finish 10 is the gate.
- A handoff with no successor action — a completed release checkpoint, for example — should be
  retired when it is written or absorbed, not left current. Waiting work belongs on a task, not in
  an indefinitely pending handoff.

Older handoffs without supersede events remain valid history. A workspace that upgrades with a
stale current handoff will see `BEHAVE-4`; the remedy is the same explicit triage, not a data
migration. The template adds the explicit setting to `config.toml`; a missing key falls back to 7.

## Rationale

The design keeps closure an explicit act while making staleness a failing check rather than a
silent condition. Replacement has a real event with a verifiable target, and age has a real gate
with two named remedies. Both stay inside the handoff protocol: the engine, task protocol and view
shape do not learn handoff names. The alternatives below were considered and rejected.

- **Automatic expiry or auto-retire.** Rejected: unread work would vanish without an actor, reason
  or event, and time would write state. A check that forces a decision is honest; a timer that
  decides is not.
- **A new handoff retires all prior pending handoffs.** Rejected: it destroys parallel branches,
  makes one session's checkpoint close another's, and is a hidden cap in a new shape.
- **Keep free-text retirement as the only replacement record.** Rejected: "superseded by" prose
  cannot be checked, cannot be read mechanically, and leaves replacement indistinguishable from
  any other closure.
- **A `stale` state or `review_by`/`disposition` fields.** Rejected for now: staleness is derived
  from time and should not be stored; extra per-handoff fields create a second source of truth and
  require migrating every record. A per-handoff deadline can be a separate decision if different
  continuations genuinely need different windows.
- **Only warn in the view or docs, without failing `check`.** Rejected: stale handoffs were already
  visible by date and still accumulated. A check that can fail is the mechanism that surfaces the
  decision at a boundary.
- **Bind replacement to tasks or introduce workstreams.** Rejected: ADR 0037 and ADR 0038 already
  showed the umbrella-task failure and preserved independent branches. The current problem is
  closure and review of continuation heads, not ownership or grouping.
- **A standalone `handoff supersede` command.** Rejected: replacement should coincide with writing
  the replacement. A command that closes a handoff without creating its successor would make the
  event point at nothing new and add a second way to perform one transition.

## Consequences

- The handoff protocol gains one event, one optional repeatable `new` parameter and one state
  setting. No state, record field, protocol, task relation, view shape, phase step or tool is added.
- The state protocol manifest gains an optional `emits` list on a command, and `STM-5` accepts a
  declared emitted event as a valid matrix column. This closes the gap between command names and
  logged event verbs without inventing a standalone command or duplicating event vocabulary in the
  checker.
- `retire` and `supersede` are distinct terminal events; history continues to list both as
  `retired`, and the per-record Events block carries the distinction. No migration rewrites old
  retirement events or old prose.
- `state check` can now fail on age as well as malformed records. The apply-update guide tells an
  upgrading workspace to triage current handoffs; a malformed handoff ID timestamp or an invalid
  `handoff_review_days` setting fails the check instead of skipping review. Release handoffs
  without a successor should be retired rather than left pending.
- The protocol STM, policy README, state Start guidance, session-lifecycle skill, configuration,
  reference docs, exact-output tests and the reference suite describe and exercise the new event,
  command guard and review check together. The `v0.9.0` and earlier tags are immutable.
- ADR 0038's "no automatic supersession" remains true: nothing is closed without a named action.
  Its revisit clause about accumulating current handoffs is addressed by explicit replacement and
  the review clock, not by a hidden cap.

## Revisit when

- Different continuations need different review deadlines, or the owner wants scheduled review
  prompts: design an explicit per-handoff requirement or a separate review protocol; do not hide
  per-handoff dates in prose.
- Replacement ceases to be a single successor head (fan-out or fan-in continuations): design a
  relation or workstream identity rather than overloading the event text.
- A receipt must transfer responsibility or authority: add a separate acceptance/lease step; do
  not make acknowledgement reset the review clock or grant execution ownership.
- The review clock produces blanket retirement without reading: examine the window and the Start
  triage, not by silently removing the failing check.
