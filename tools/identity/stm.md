# matrix: tenure
initial: vacant

## States

- `vacant` — no session holds the role; its TEN log is empty or ends with release.
- `active` — exactly one session holds the role and there is no open offer.
- `offered` — exactly one session holds the role and one successor offer is open.

## Events

- `assume` — an unbound session takes a vacant role.
- `offer` — the current holder opens a successor offer, referencing a handoff.
- `accept` — an unbound non-holder accepts the open offer and becomes holder.
- `withdraw` — the current holder withdraws the open offer.
- `release` — the current holder releases the role, leaving it vacant.
- `recover` — an unbound non-holder replaces the current holder with owner authorization and a reason.

## Matrix

| state \ event | assume | offer | accept | withdraw | release | recover |
|---|---|---|---|---|---|---|
| vacant (initial) | [actor unbound; card valid] append assume → active | ✗ | ✗ | ✗ | ✗ | ✗ |
| active | ✗ | [actor = holder; handoff HND] append offer: HND → offered | ✗ | ✗ | [actor = holder; reason] append release: reason → vacant | [actor unbound, ≠ holder; reason] append recover: reason → active |
| offered | ✗ | ✗ | [actor unbound, ≠ holder; synthesis] append accept: synthesis → active | [actor = holder; reason] append withdraw: reason → active | ✗ | ✗ |

## Guards

- `vacant/assume` — the role card is valid, the role has its one TEN record, replay finds no holder or open offer, and the actor is unbound in the derived office; append `assume` with no text.
- `active/offer` — the actor is the current holder, no offer is open, and the text is an HND ID; append `offer: HND…`; the holder does not change.
- `active/release` — the actor is the current holder, no offer is open, and the reason is non-empty; append `release: reason`; the role becomes vacant.
- `active/recover` — the actor is an unbound non-holder in the derived office, no offer is open, and the reason is non-empty; append `recover: reason`; `forced` is the recover verb itself.
- `offered/accept` — the actor is an unbound non-holder in the derived office and the synthesis is non-empty; append `accept: synthesis`; the open offer closes and the actor becomes holder.
- `offered/withdraw` — the actor is the current holder and the reason is non-empty; append `withdraw: reason`; the offer closes and the holder stays.

## Invariants

- exactly one TEN record per role; every TEN role names an existing PER card; role cards carry only the charter.
- one current holder per role; one held role per session in the derived office (active or offered); at most one open offer. Each TEN is replayed independently in line order; cross-record events have no global sequence, so the session-binding invariant is enforced by command admission before append and by rejecting a derived office where a session holds more than one role.
- a TEN log is append-only: lines are only appended, never edited, reordered or deleted; line order is the authoritative order within a role.
- `at` is a local RFC 3339 timestamp with an offset, not in the future, and non-decreasing within a TEN; it is display, audit, history-window and global-history ordering data.
- from, to, written_by, open-offer state, handoff and forced are derived by replay; they are not stored in the record or event lines.
- offer and accept carry the work handoff; no tenure event carries a task or task reference.
- no TTL, heartbeat or automatic transfer; `active` records a holder, not proof that the holder is alive; recover is the forced path with a reason.
- global `history.md` is a projection: events in the window sort by `at` ascending, then TEN ID ascending, then event line order; within a TEN, line order is authoritative.

## Notes

- `at` orders the global history projection and window, never the transitions inside a role log, and it is not used to order events across independent TEN records.
- Historical overlap between two roles, later resolved so that the derived office is valid, cannot be ordered or reconstructed without a global event sequence. The current office binding and every individual transition remain checkable.
