---
name: identity-lifecycle
description: "Optional capability. Check, create, assume, hold, release, or take over a durable persona lease."
---

# Identity lifecycle

An identity is a durable actor with a persona card and a lease held by one session. This method keeps that actor continuous without inventing a persona or silently taking one from another session.

## When to use

- The optional identity tool is enabled and a session must act under a named, durable persona.
- A persona is being handed from one session to another.
- A lease must be released with a succession record.
- A stale or conflicting lease must be understood before taking over.

## When not to use

- The optional identity tool is disabled: stay anonymous.
- A one-off role-play request needs no durable actor.
- The work is a task, a memory claim, or a state record; identity is none of those.
- No persona exists and the user has not asked to create one.

## Before you start

- Run `python tools/tools.py spec` and confirm the optional `identity` tool is enabled. If it is absent, stop; do not create `.agents/identity/` by hand.
- Read `python tools/tools.py identity read current` before deciding anything.
- If no identity exists, an anonymous session is valid. Do not invent a persona.
- Read `references/card.md` before creating or editing a persona card.

## Method

1. Decide whether the work needs a durable actor. If it does not, remain anonymous and stop here.
2. Read the current leases and the persona cards. Identify whether the target identity is dormant, held by this session, or held by another session.
3. Create a persona only from an explicit user intent. `python tools/tools.py identity new --display "…"` creates the skeleton; fill it using `references/card.md`, then run `python tools/tools.py identity check`.
4. Assume a dormant identity with `python tools/tools.py identity assume <ID>`. Then read the current view and confirm that this session is the holder.
5. Hold at most one identity per session. Do not assume a second one, and do not imply an identity this session does not hold.
6. Take over only when the user has asked for it and the reason is real. `python tools/tools.py identity takeover <ID> --reason "…"` records the reason; never make a silent takeover.
7. Release with a succession. Create `python tools/tools.py state succession new --identity <ID> --title "…"`, fill the succession, then `python tools/tools.py identity release <ID> --succession <SUC>`.
8. A successor accepts the succession with `python tools/tools.py state succession accept <SUC> --synthesis "…"`, then assumes the same identity with `python tools/tools.py identity assume <ID> --succession <SUC>`.
9. Regenerate and verify with `python tools/tools.py identity fold`, `python tools/tools.py identity check`, and `python tools/tools.py identity read current`.

## Done when

- `python tools/tools.py identity read current` shows this session as the holder, or explicitly shows that the session is anonymous.
- `python tools/tools.py identity check` exits 0.
- No session holds more than one lease, and no identity has two active holders.
- A release has a succession ID; a takeover has a reason.
- The persona card follows `references/card.md` and passes the identity check.

## Failure modes

- The identity tool is absent → stop; do not create the area or claim a persona.
- Another session holds the target identity → do not release or take it silently; report the overlap and ask for the takeover decision.
- A release has no succession → stop; the release command must not be forced.
- A takeover has no reason → stop; a takeover without a recorded reason is a silent theft.
- The card is malformed → fix the card and run `python tools/tools.py identity check` before assuming.
- The session is anonymous → do not speak as a persona or write persona-shaped claims.

## Example

A new session needs the workspace steward identity. It reads the current view, finds the identity dormant, and creates no new persona. It fills the existing card if needed, assumes the lease, and confirms the current view. At the end, it creates a succession, fills it, releases the lease, and the next session accepts the same succession before assuming.

## Resources

| Resource | Use when |
|---|---|
| `references/card.md` | Creating or reviewing a persona card. |
