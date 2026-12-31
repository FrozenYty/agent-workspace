# persona — policy

A persona is one durable role charter. It has a role, decisions it owns, decisions it leaves, a
voice, its usual overreach, and anchors. It describes the role, not a session, a task, a mood or
the tenure history.

## Card

    ---
    kind: persona
    ---

    # <display>

    *optional gloss*

    ## Role
    ## Owns
    ## Leaves
    ## Voice
    ## Overreach
    ## Anchors

The file name is the ID, not a field. The card has no ID inside it. The kind
line is the only frontmatter field.

## Identity kinds

`persona` is the only built-in kind. A future kind is a different card schema,
not a role preset. Do not add a kind merely to name a job.

## Role and tenure

Role cards live under `.agents/identity/roles/`. Each role has one tenure record under
`.agents/identity/tenures/`; its append-only `Events` log records who holds the role, open offers
and the complete history, replayed in line order. The card has no holder, state, history or
generated block and never grows with tenure. See `tools/identity/README.md` for routing and
`tools/identity/stm.md` for the role office matrix. An anonymous session does not claim a role.

Write the card as a role charter: role-specific decisions and boundaries, not a policy manual or
procedure. The [identity owner README](../../README.md#role-card) owns the contract and the
identity-lifecycle `references/card.md` owns the writing standard.
