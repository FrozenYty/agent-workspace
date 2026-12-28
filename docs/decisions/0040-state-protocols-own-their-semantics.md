# 0040 — State protocols own their semantics; task is a bounded commitment

- **Status:** Accepted
- **Date:** 2026-12-17
- **Supersedes:** —
- **Superseded by:** —

> Amended by [ADR 0053](0053-roles-hold-tenure-events.md): state protocols are `task` and
> `handoff` only; identity owns its `tenure` protocol. The rule that each protocol directory owns
> its semantics remains.

## Context

The state engine already discovers protocols and never names `task`, `handoff` or
`succession`. Each protocol directory owns its manifest, STM, module, README and
checks. In practice, however, four pieces of protocol meaning were still owned by
the engine or duplicated:

- `_in_history()` hardcoded `resolved_at` while the manifest declared
  `status_field` and terminal states but no terminal-time role. A protocol with a
  different field name would silently fall out of history; invalid terminal times
  were validated only where a protocol remembered to do so.
- Task and handoff each implemented their own Events parser and validation. The
  handoff checked timestamps, actors and order; task's parser ignored malformed
  lines and did not rebuild state from events.
- The same rule could be written in the STM, README, handler and `problems()`
  without any coupling. `note` actor, `adopt` self-takeover, `wait`/`yield`
  waiting semantics and empty reasons drifted between those copies.
- `state-protocol.md` was beginning to repeat per-protocol ordering tables that
  also lived in each protocol README, creating a second home for protocol facts.

Task also needed a sharper contract. Its protocol allowed one task to become a
384-line, four-day umbrella with 28 claims, 27 yields and 74 notes. A task is a
commitment, not a project, checklist or session diary.

## Decision

### 1. Engine owns roles and mechanics; protocol owns meaning

- The engine knows only declared roles: `status_field`, terminal states,
  `terminal_time` and `event_log`, plus the record envelope (`protocol`, `id`) and
  view mechanics. It has no protocol, state, event-verb or protocol-field names.
- A protocol with terminal states declares `terminal_time`, naming a declared
  `timestamp` field. The engine uses that role for history and validates terminal
  and non-terminal presence plus RFC 3339 syntax generically.
- Protocol statuses, events, guards, transitions, evidence/reason rules, view
  selection/status/order/time and protocol checks live in the protocol's manifest,
  STM, module and README.
- `state-protocol.md` owns only the universal contract: attention-first current
  ordering, resolved-time history, alphabetical sections/Counts, view format,
  event envelope and the new-protocol checklist. Per-protocol attention mappings,
  natural keys and time sources stay in each protocol README.

### 2. A shared Events envelope with protocol-owned replay

- `tools/state/eventlog.py` owns the generated marker, one-event-per-line format,
  append helper, malformed-line reporting, RFC 3339 and non-decreasing event times,
  actor-session references and declared-verb checks.
- A protocol that declares `event_log` exports `EVENT_VERBS` and implements
  `replay(engine, record, events)`. Replay owns the protocol's guards, transitions,
  required text, evidence, terminal-time agreement and any protocol-specific
  rules, then reconstructs `progress`/`state`, claim/waiting, receipts and
  `resolved_at` and requires them to equal the frontmatter.
- The engine invokes the shared envelope check and `replay()`; it does not
  interpret a verb. A protocol without an event log does not have to use event
  sourcing.
- This is the record-local audit log, not the `publishes`/`subscribes` event bus.

### 3. Task is a bounded commitment

- One task is one outcome with an acceptance contract (`Goal` + `Done when`),
  one accountable holder (`claimed_by`) and evidence-backed resolution.
- If scope grows beyond `Done when`, finish/cancel and create a new task.
  `reopen` is only for premature resolution or regression of the same commitment.
- `open` means unresolved, not unstarted. Claim is answerability: only the holder
  changes claim, waiting or progress; `adopt` requires another holder and a
  non-empty reason; `yield` releases the claim.
- Waiting is a task-level condition: it survives `yield` and `adopt`, may exist
  without a holder, repeats replace the text, and only a holder sets or clears it.
  Finish/cancel/reopen clear it.
- `note` is an observation any workspace session may append; it never changes
  state. `finish` requires checked evidence, `cancel`/`reopen` a non-empty reason,
  and `reopen` may be done by any session.
- Task sections must be non-empty; all event-derived fields and `resolved_at` must
  match replay. `replay()` rejects impossible sequences, including self-adopt,
  waiting without a setting event, and an open task without a reopen after a
  terminal event.

### 4. Future protocols inherit the contract

The "Adding a protocol" checklist in `state-protocol.md` requires declared roles,
shared eventlog/replay where applicable, protocol-owned view order and time,
transition/refusal tests and no engine edit. Protocol-specific facts do not go
into central tables or engine branches.

## Rationale

- The engine is the centre; the centre must not know protocol names (ADR 0003).
  `resolved_at` was a hidden name dependency; a declared role removes it.
- An event log is only authoritative if malformed lines, unknown actors, backwards
  times and impossible sequences can fail the check. Sharing the envelope gives
  every event protocol the same strength without centralising anyone's verbs.
- Documentation and code drift unless the executable check and replay enforce the
  rules. The shared replay hook is the protocol's executable semantics; the STM
  and README stay its explanation.
- A bounded task is a commitment a successor can accept, finish, cancel or reopen.
  An umbrella task can never fail its `Done when` and therefore cannot be
  accountable. One task can cover many steps; steps do not each become tasks.

## Consequences

- `state.py` reads `terminal_time`/`event_log` roles; `_in_history()` uses the
  declared field. `timestamp` fields are validated generically; the task,
  handoff and succession manifests declare `terminal_time = "resolved_at"`.
- `eventlog.py` is new; task and handoff use it and export `EVENT_VERBS` and
  `replay()`. Handoff's previous parser/checks and task's partial checks are
  replaced, not duplicated. Succession has no event log.
- Task handlers reject self-adopt, empty reasons and empty sections; `note` is
  allowed by any session; waiting survives yield/adopt; replay validates the full
  Events sequence and terminal time.
- Task/handoff/succession READMEs own their sorting/time mappings; the
  per-protocol order table is removed from `state-protocol.md`.
- Existing state records need no rewrite: every current task and handoff must
  replay successfully and every terminal record must carry a valid terminal
  time. If a record cannot, the check must fail rather than adding a legacy path.
- New protocols declare roles and replay; no engine branch is added for them.

## Revisit when

- a protocol's terminal time is derived rather than stored, needing a protocol
  hook instead of a declared field;
- a protocol's event log is not a linear append-only sequence, so the shared
  envelope/replay contract no longer fits;
- task needs explicit priority, due time or dependencies, which would change the
  attention mapping;
- a second kind of generated log needs envelope rules different from the Events
  block.
