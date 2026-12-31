---
name: identity-lifecycle
description: "Optional capability. Adopt, hold, offer, accept, withdraw, release or recover a durable role under identity tenure."
---

# Identity lifecycle

An identity is a durable role charter plus one tenure record whose `Events` log is append-only.
The current holder is derived by replaying that log, not stored in the card. This method creates
and transfers a role without inventing a persona, silently taking a role from another session, or
letting a role card grow into a history log.

## When to use

- The optional identity tool is enabled and the owner asks to create or edit a role charter,
  assume a vacant role, offer or accept a role transfer, withdraw an offer, release a role or
  recover a role.
- A session needs to interpret its `identity brief` or hand a role to another session.
- A role's holder is gone or uncooperative and the owner explicitly asks for a forced recovery.

## When not to use

- The optional identity tool is disabled: stay anonymous and do not create `.agents/identity/`.
- A one-off role-play request needs no durable role.
- The work is a task, a handoff, a memory claim or a handbook page; identity owns none of those.
- No role exists and the owner has not asked to create one; an anonymous session is valid.
- The owner has not asked to change a role charter or a tenure event. Do not infer consent from
  a task, a skill match or a previous session.

## Before you start

- Run `python tools/tools.py spec` and confirm the optional `identity` tool is enabled. If it is
  absent, stop; do not create the area by hand.
- Run `python tools/tools.py identity brief` and read it. A holder gets the role charter and
  adoption instruction; an anonymous session gets `roles: N` and only current holders/open offers,
  never another role's charter. Run `python tools/tools.py identity read current` and
  `identity list` when you need the current office view or must find a vacant role, which the
  anonymous brief does not list. Identify whether the role is vacant, held by this session,
  offered, or held by another session before choosing an action.
- Read `references/card.md` before creating or editing a role card, and read
  `tools/identity/README.md` for the record, view and command contract.
- For an offer, create and fill the work handoff first as the current holder, following the
  `session-lifecycle` skill and the state handoff protocol. An offer without a handoff written by
  that holder fails aggregate `check`.
- Recover needs an explicit owner request; the owner's authorization is a process fact, not
  something the filesystem or a check can authenticate.

## Method

1. Decide whether the work needs a durable role. If it does not, remain anonymous and stop here.
2. Read the brief and current view. Choose only the transition the role state allows: `assume`
   from vacant, `offer`/`release`/`recover` from active without an open offer, and
   `accept`/`withdraw` from offered. Never force a role into an impossible transition.
3. Create a role only from an explicit owner request. `python tools/tools.py identity new
   --display "…"` writes a vacant PER skeleton and its empty TEN record, then prints the PER ID;
   fill the six sections using `references/card.md`, then run
   `python tools/tools.py identity check`. Creating a role creates no tenure event and makes no
   session its holder.
4. Edit a role card only when the owner asks. The owner defines the charter; edits take effect on
   the next `identity brief`, with git as the content history. Do not add a holder, state,
   tenure history, link or generated block to the card.
5. Assume a vacant role with `python tools/tools.py identity assume <PER>`. Then run
   `identity brief` and confirm this session is the holder. Adopt the charter it prints: let
   Voice, Owns, Leaves, Overreach and Anchors shape how you act and decide. A role is not tool
   permission. The command appends `assume` to the role's TEN record and prints that TEN ID; later
   events for the same role print the same TEN ID.
6. Hold at most one role per session. Do not assume, accept or recover a second role. Re-run
   `identity brief` after context compaction or a long gap; do not carry a remembered charter
   when the file can be read again.
7. To transfer, act as the current holder. Write or refresh the handoff, fill it, then run
   `python tools/tools.py identity offer <PER> --handoff <HND>`. This opens one offer and does not
   change the holder. Tell the successor to read the handoff and the offer. Offer and accept share
   the role's one TEN record; there is no separate offer or event ID.
8. The successor must be an unbound session other than the holder. It reads the handoff and then
   accepts with `python tools/tools.py identity accept <PER> --synthesis "…"`, restating the
   charter and the handoff in its own words. The offer closes and the successor becomes the sole
   holder; the old holder is anonymous. Both sessions run `identity brief` to confirm the route.
9. The current holder may withdraw an open offer with
   `python tools/tools.py identity withdraw <PER> --reason "…"`; the holder stays. The current
   holder may release an active role with no open offer using
   `python tools/tools.py identity release <PER> --reason "…"`; the role becomes vacant. Close or
   withdraw an offer before release.
10. Use `python tools/tools.py identity recover <PER> --reason "…"` only when the owner explicitly
    asks, the role has a holder, there is no open offer, and this session is an unbound non-holder.
    It replaces the holder in one forced event with a recorded reason. Never call it a normal
    transfer, never omit the reason, and never use it while an offer is open. `forced` is derived
    from `recover`; it is not a stored field.
11. Regenerate and verify with `python tools/tools.py identity fold`,
    `python tools/tools.py identity check`, `python tools/tools.py identity read current` and
    `python tools/tools.py identity brief`. If a state handoff was involved, also run
    `python tools/tools.py state check` and `python tools/tools.py check`. Do not hand-edit the
    generated views.

## Done when

- `python tools/tools.py identity brief` shows this session as the holder with the current role's
  complete charter and adoption instruction, or explicitly shows it as anonymous/no-session.
- If this session is the holder, the current charter has been read and adopted; Voice, Owns,
  Leaves, Overreach and Anchors are reflected in the work and scope, and the role is treated as
  stewardship, not permission.
- `python tools/tools.py identity check` exits 0, and aggregate `python tools/tools.py check` exits
  0 on the final tree.
- The office invariants hold: each role has exactly one TEN record, one holder per active role,
  one role per session, and at most one open offer; every offer references an existing handoff
  written by the offering holder; accepted offers carry a non-empty synthesis;
  withdraw/release/recover carry a non-empty reason; recover is forced and explicitly
  owner-requested.
- New or changed records are in `roles/` and `tenures/` only; the role card has no holder, state,
  history or generated content; the TEN body is `# Tenure` with one `## Events` marker and
  append-only lines in non-decreasing `at` order; the views match a fresh fold.
- Every tenure-mutating command printed the role's TEN ID; the same role keeps the same TEN ID
  across events.

## Failure modes

- The identity tool is absent → stop; do not create the area and do not claim a role.
- Another session holds the target role → do not assume, accept or recover silently; report the
  overlap and ask the owner whether to open an offer or request a recovery.
- The role is vacant → do not offer, accept, withdraw, release or recover; use `assume` if the
  owner wants this session to take it.
- The role already has an open offer → do not offer, release or recover; finish with `accept` or
  `withdraw` first.
- This session already holds a role → do not assume, accept or recover another; one session holds
  at most one role.
- No open offer → `accept` and `withdraw` must refuse; do not invent an offer record.
- The offer has no handoff or the handoff was written by another session → fix the handoff with the
  current holder before relying on the offer; aggregate `check` must pass.
- A required synthesis or reason is missing → stop and ask; never bypass the command or hand-write
  a TEN event line.
- The card is malformed → fix it with `references/card.md` and run `identity check` before assuming;
  do not weaken the check.
- The session is anonymous → do not speak as a role, claim a holder, or write persona-shaped
  claims. A one-off voice is not a durable role.
- Legacy event-per-file TEN records appear → do not convert, merge, import or archive them under
  the current area; report the check problem and ask the owner. This model has no compatibility
  path: a role has one append-only TEN `Events` log.

## Example

A new session needs the workspace steward role. It runs `identity brief`, sees `state: anonymous`,
then uses `identity read current` or `identity list` to find the vacant role. It reads the existing
card and its TEN record if present (creating them only if the owner asks) and runs `identity
assume`, which prints the TEN ID; its next brief prints the full charter and adoption instruction.
At the end it writes and fills a handoff as holder, offers the role with `identity offer`, and
stops claiming the role. The next session is anonymous, sees the listed offer and reads the
handoff, accepts with a synthesis, and its brief now shows the full charter and the current
handoff. The old holder's brief now shows anonymous.

## Resources

| Resource | Use when |
|---|---|
| `references/card.md` | Creating or reviewing a persona card. |
