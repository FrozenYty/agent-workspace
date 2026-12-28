# matrix: tenure
initial: vacant

## States

- `vacant` — no session holds the role.
- `active` — exactly one session holds the role and there is no open offer.
- `offered` — exactly one session holds the role and one successor offer is open.

## Events

- `assume` — an unbound session takes a vacant role.
- `offer` — the current holder opens a successor offer, referencing a handoff.
- `accept` — an unbound session accepts the open offer and becomes holder.
- `withdraw` — the current holder withdraws the open offer.
- `release` — the current holder releases the role, leaving it vacant.
- `recover` — an unbound session replaces the current holder with owner authorization and a reason.

## Matrix

| state \ event | assume | offer | accept | withdraw | release | recover |
|---|---|---|---|---|---|---|
| vacant (initial) | [actor unbound] assume() → active | ✗ | ✗ | ✗ | ✗ | ✗ |
| active | ✗ | [actor = holder; handoff] offer(HND…) → offered | ✗ | ✗ | [actor = holder; reason] release(reason) → vacant | [actor unbound, ≠ holder; reason] recover(reason) → active |
| offered | ✗ | ✗ | [actor unbound, ≠ holder; synthesis] accept(synthesis) → active | [actor = holder; reason] withdraw(reason) → active | ✗ | ✗ |

## Guards

- `vacant/assume` — the actor is unbound, the role card is valid, and the role is vacant.
- `active/offer` — the actor is the current holder, no offer is open, and the handoff is an HND ID.
- `active/release` — the actor is the current holder, no offer is open, and the reason is non-empty.
- `active/recover` — the actor is an unbound non-holder, no offer is open, and the reason is non-empty; the event is forced.
- `offered/accept` — the actor is an unbound non-holder and the synthesis is non-empty; the accept closes the open offer.
- `offered/withdraw` — the actor is the current holder and the reason is non-empty; the holder does not change.

## Invariants

- one current holder per role; one held role per session (active or offered).
- a role has at most one open offer; accept and withdraw close the open offer once.
- effective events (assume, accept, release, recover) advance generation consecutively; offer and withdraw use the next generation.
- accept, release and recover end the previous holder's tenure; the current holder is derived from the latest effective event.
- offer and accept carry the work handoff; no tenure event carries a task or task reference.
- tenure events are append-only and immutable; role cards carry only the charter.
- no TTL, heartbeat or automatic transfer; recover is the forced path with a reason.
