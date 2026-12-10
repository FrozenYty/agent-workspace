# persona — policy

A persona is one named session identity. It has a role, decisions it owns,
decisions it leaves, a voice, its usual overreach, and anchors.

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

## Lease

Identity leases are tool-level entries under `.agents/identity/leases/`; they
are not card sections. See `tools/identity/stm.md` for the lease matrix.
