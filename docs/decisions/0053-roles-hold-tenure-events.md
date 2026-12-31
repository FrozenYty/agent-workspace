# 0053 — Roles hold tenure events

- **Status:** Accepted
- **Date:** 2026-12-29
- **Supersedes:** 0015
- **Superseded by:** —

> Supersedes [ADR 0015](0015-identity-is-a-lease.md) and the succession-client clauses of
> [ADR 0014](0014-state-is-a-protocol-surface.md). Role cards, tenure events and read-side routing
> replace the LSE lease ledger, the SUC state protocol and the takeover command. State keeps task
> and handoff only.
>
> Amended by [ADR 0054](0054-tenure-is-one-role-log.md): the tenure storage unit is now one
> append-only TEN `Events` log per role. The event-level fields, generation, event IDs and
> TEN-ID global order described below are replaced; the pure role card, office STM, guards,
> handoff link, routing and startup delivery remain.

## Context

ADR 0015 made identity a persona card plus an append-only lease ledger (`LSE…`), while the state
surface owned a succession protocol (`SUC…`). A holder transferred a role by creating a
succession, releasing the lease and having a successor accept the succession and assume the
lease. That kept the card small and separated work handoff from role holding, but it scattered one
office across two ledgers and three records:

- `identity/current.md` printed only a lease table, so a session could hold a persona without
  ever loading its Voice, Owns, Leaves, Overreach or Anchors. The card did not reliably affect
  behavior.
- `takeover` replaced a holder with a reason but had no distinct forced marker; normal release
  required a succession, while the relationship between lease time, lease order and state
  succession acceptance was split across two tools.
- The lease and succession records both named a transfer, so a reader had to reconcile two
  histories and two checks; a successor could accept a succession that did not name an open
  offer.
- The lease protocol carried microsecond timestamps to order same-second transfers, while role
  state, history and acceptance still had to be reconstructed from the record chain. There was
  no single place where the office's complete state and history could be replayed.

The owner asked for a thorough identity redesign with no compatibility layer: pure role charters,
independent tenure history, read-side routing and a real startup delivery path, while keeping the
workspace free of plugin or harness-specific injection. The problem is not the lack of a tool;
it is the lack of a crisp office model and a reliable, ordinary way to load the charter.

## Decision

- **Role cards are pure charters.** A role is `.agents/identity/roles/PER….md`, with exactly
  `kind: persona` in frontmatter, one H1, an optional one-line italic gloss and six fixed
  sections: `Role` (paragraph), `Owns` (bullets), `Leaves` (bullets `decision — recipient`),
  `Voice` (paragraph), `Overreach` (paragraph) and `Anchors` (bullets). A card has no holder,
  state, tenure history, generated block, link or version field and does not grow with tenure.
  Owner edits take effect immediately; git is the content history; there is no card hash or
  reacceptance ritual.
- **Tenure is an append-only event log.** A tenure event is `.agents/identity/tenures/TEN….md`
  with one immutable event per record, in canonical field order: `id`, `role`, `event`,
  `generation`, `from`, `to`, `offer`, `handoff`, `written_by`, `synthesis`, `reason`, `forced`,
  `at`. The events are `assume`, `offer`, `accept`, `withdraw`, `release` and `recover`. There is
  no record-level `state` or `resolved_at`; the record is the event. TEN ID ascending is the
  authoritative event order. `at` is local RFC 3339 with an offset and serves display, audit and
  the history window only, never ordering.
- **Generation names the tenure an event belongs to.** Effective events (`assume`, `accept`,
  `release`, `recover`) carry contiguous generations `1, 2, 3, …`; `offer` and `withdraw` carry the
  next generation; `accept` must equal its open offer's generation; `withdraw` does not consume
  the number.
- **The office matrix is role-level.** States are `vacant` (initial), `active` and `offered`, with
  no terminal state. `vacant` + `assume` → `active`; `active` + `offer` → `offered`; `active` +
  `release` → `vacant`; `active` + `recover` → `active`; `offered` + `accept` → `active`;
  `offered` + `withdraw` → `active`; everything else is impossible. One role has at most one
  holder, one session holds at most one role (active or offered) and a role has at most one open
  offer.
  `assume`, `accept` and `recover` require an unbound actor; `accept` and `recover` require a
  non-holder; `offer`, `withdraw` and `release` require the current holder. `accept` closes the
  offer and replaces the holder in one event.
- **`offer` names the work handoff; identity never owns state.** An `offer` carries a required
  HND ID. Identity validates only its format; aggregate `check` owns the cross-area rule that the
  handoff exists, has protocol `handoff` and was written by the offering holder. Identity does not
  import state.
- **There is no takeover and no automatic transfer.** `recover` is the explicit forced path: it
  requires a reason and records `forced: true`, and may run only while an offer is not open, by an
  unbound non-holder. There is no TTL, heartbeat, automatic expiry, automatic release or fencing
  daemon. `active` names the recorded holder; it does not prove liveness. The owner's
  authorization for recover is a process fact that the filesystem cannot authenticate.
- **Routing is read-side.** The card stays a pure charter; generated views and command output
  compose facts by ID. `identity current.md` has `Active roles` (`Role | Persona | Holder |
  Tenure | Since`) and `Open offers` (`Role | Persona | From | Handoff | Offered`); `history.md`
  has `Tenures` (`Event | Tenure | Role | Persona | From → To | At`). `identity show` prints a
  generated route block followed by the card; `identity history` prints a role's TEN chain;
  `identity brief` routes the current session to its role.
- **`identity brief` is the delivery path.** It is read-only optional-tool startup step 15 and
  adds no new AGENTS Start step. A holder receives the complete current charter, an explicit
  adoption instruction, current tenure/handoff/open-offer state and route hints. An anonymous
  session receives its anonymous state and the role/offer overview but no other role's charter.
  A session without a binding receives `no-session`. Startup never mutates a role or tenure.
  AGENTS Work carries one generic rule: read the current role view, load the current charter when
  this session holds a role, let its Voice/Owns/Leaves/Overreach/Anchors shape behavior, treat the
  role as stewardship rather than permission, and never claim a role while anonymous. The owner
  README and identity-lifecycle skill own the procedure; no plugin, system-prompt hook or
  harness-specific tool is required.
- **Identity is its own protocol and state loses succession.** Identity declares the `tenure`
  protocol with prefix `TEN`; state declares only `task` and `handoff`, with `TSK`/`HND` prefixes.
  Identity check validates cards, TEN fields/events, replay and views; aggregate `check` runs it
  and the offer-to-handoff cross-check. Identity has no finish row; aggregate `check` at finish 10
  already closes it.
- **No compatibility layer.** LSE, SUC, the state succession protocol, lease views, takeover and
  their commands are removed. No converter, legacy archive or dual reader is written. Old
  records are preserved only by git history. A checkout that wants identity cuts over
  deliberately to pure PER cards and a fresh first `assume` TEN; old holders and old succession
  history are not fabricated into tenure events.

## Rationale

- **One fact, one home.** A role's charter belongs to the role card; who held it and how it
  changed belongs to its tenure events; work continuity belongs to a handoff. Combining them
  would blur the card into a growing log; splitting them across lease and succession duplicated
  the office in two tools.
- **Role definition and binding are different objects.** This follows the same separation as
  Kubernetes RBAC's `Role` and `RoleBinding`: a role definition does not grow with each binding.
  A replayable event log is the office's binding history.
- **Persistent role versus execution session.** Temporal's workflow/run split and agent-identity
  designs distinguish a durable actor from a session credential. One role has one current holder
  at a time, but the role outlives that holder; a new session must become holder explicitly.
- **The card does not need an injection mechanism to be visible.** A read-only brief at startup,
  a generic AGENTS rule, a self-contained skill and a checkable record are enough to make the
  charter reliably available in any harness. Refusing plugin injection keeps the workspace
  independent of any agent runtime and keeps the delivery contract honest about being
  instruction-level.
- **The no-daemon boundary is real.** A filesystem workspace cannot prove a holder is alive or
  stop an old holder from acting outside identity commands. The design records liveness as
  unknown, avoids TTL fiction and makes the abnormal path auditable with `recover`.
- **Handoffs need acceptance, not just writing.** `accept` carries a synthesis from the incoming
  session, and the offer binds the handoff to the outgoing holder; this gives the office
  transfer a read-back while leaving the work brief itself in state.
- **The check must be able to fail.** Cards, field order, event guards, generation continuity,
  holder uniqueness, open-offer closure, view agreement and cross-area offer links all produce
  findings. A green check does not prove that a model adopted a charter, followed a Voice or
  resisted an Overreach; that remains a separate behavioral question.

## Consequences

- Existing identity areas and state succession records are not readable after this change.
  Specializations must merge the new template, remove old identity/SUC records deliberately
  (preserving git history if needed), author pure PER cards, write a first `assume` TEN and
  regenerate views. The apply-update guide owns that breaking procedure.
- Identity views, commands and startup output change. Startup becomes 10/15/20/25/30/40/50 when
  both optional tools are enabled; finish is 10/20 when memory is enabled and 10 otherwise.
  Identity's `identity check` remains a command and runs inside aggregate `check`.
- Identity's `history_days` bounds only generated history; all TEN events remain on disk. The
  history window uses `at`'s local date, while order and generation use TEN ID order.
- The office authority is limited to who may act on a role and when. Work decisions in task,
  handoff, memory, handbook and release remain their owners' responsibility unless a future,
  explicit role guard is designed for a named decision.
- Role cards remain small; tenure history remains auditable; the read-side routes give a holder
  the full charter without making the card a history log.

## Revisit when

- A successor must be named in advance rather than accepting any open offer, or a role needs
  multiple simultaneous holders.
- The owner requires an explicit charter-change acceptance event or a card hash; current behavior
  is owner edits take effect immediately.
- A named work decision must be hard-gated to a role holder (for example memory verification,
  release approval or handoff closure); design that guard in the owning tool with a listed
  decision, not as a generic RBAC layer.
- A host supplies a trustworthy liveness or fencing mechanism that can make stale holders
  impossible; only then would TTL or automatic recovery be considered.
- Real-session acceptance shows the brief, AGENTS rule and skill are not enough to make Voice and
  Overreach influence behavior, or a different delivery mechanism is needed without breaking the
  no-plugin requirement.
