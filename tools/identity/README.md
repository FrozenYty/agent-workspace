# identity — optional session identity

Identity gives a session one persistent, named identity and records which
session currently holds it. It is not state, memory or tmp.

Identity is optional. Enabling it does not require or create a persona; a
session is anonymous until it assumes one.

## Model

```text
identity   durable actor: PER ID and a persona card
session    one host conversation
lease      which session holds an identity; recorded as LSE entries
succession state-owned protocol for continuity; identity is its client
```

Identity does not import state. It records succession IDs and leaves their
contents to `python tools/tools.py state check`; `identity check` validates cards, lease
entries and generated views only.

## Area

The public template does not seed this area. When identity is enabled,
`identity fold` creates the area and its generated views; `identity new` writes
the first card.

```text
.agents/identity/
├── entries/                 PER…md identity cards
├── leases/                  LSE…md lease entries
├── current.md               generated: active leases
└── history.md               generated: recent lease transfers
```

## IDs

```text
PER + UTC YYYYMMDDTHHMMSSZ + four Crockford chars
LSE + UTC YYYYMMDDTHHMMSSZ + four Crockford chars
```

The file name is the ID. A card has no ID inside it. A lease entry repeats `id`
in frontmatter so its shape is self-checking.

## Persona card

```markdown
---
kind: persona
---

# V.E.S.T.A.

*Optional one-line gloss.*

## Role
## Owns
## Leaves
## Voice
## Overreach
## Anchors
```

The section names, types and required state are declared in
[kinds/persona/kind.toml](kinds/persona/kind.toml); the engine does not hardcode
them. `gloss = true` allows one optional italic line between the H1 and the
first section.

- `persona` uses paragraphs for Role/Voice/Overreach and bullets for
  Owns/Leaves/Anchors.
- Leaves items use `<decision> — <recipient>`.
- No tables, placeholders, frontmatter beyond `kind`, or extra sections.
- `persona` is the only built-in kind. Role presets are user content, not a
  kind; no templates ship.

## Lease entry

The fields are declared in [protocol.toml](protocol.toml); the engine does not
hardcode the field set. `protocol.toml` is the `lease` protocol manifest;
[stm.md](stm.md) is its companion matrix, and `tool.toml` declares
`protocol = "protocol.toml"`. The lease state is derived from append-only lease
entries: `dormant` means no active lease, `active` means exactly one holder, so
there is no `status` field.

```markdown
---
id: LSE…
at: 2026-12-10T17:25:34.123456+08:00
identity: PER…
from: null
to: session-…
succession: null
reason: null
---

# Lease — PER…
```

- One entry per transfer; append-only.
- `at` is the authoritative local time with microseconds, so same-second
  transfers keep their order.
- `from`/`to` decide the transfer type:

| Type | from | to | succession | reason |
|---|---|---|---|---|
| assume | null | session | optional | null |
| release | session | null | required SUC | null |
| takeover | session | session | optional | required |

- A session holds at most one identity; an identity has at most one active
  session.
- The lifecycle matrix is [stm.md](stm.md); its method and file format follow
  the [state-transition-matrix skill](../../.agents/skills/state-transition-matrix/SKILL.md).

## Views

`python tools/tools.py identity fold` writes:

- `current.md`: active leases and counts;
- `history.md`: transfers whose `at` date is inside
  `[tools.identity].history_days`, plus total counts.

`python tools/tools.py identity read history --all` shows every transfer; `--days N`
overrides the window. Generated views are never hand-edited.

## Commands

| Command | Purpose |
|---|---|
| `identity new --display "…"` | create a PER card skeleton; no lease |
| `identity list` | list every card and its current lease |
| `identity show <ID>` | print one card and its lease |
| `identity assume <ID> [--succession SUC]` | take a dormant identity |
| `identity release <ID> --succession SUC` | release the current identity |
| `identity takeover <ID> --reason … [--succession SUC]` | replace another session |
| `identity history <ID>` | print one identity's raw lease entries |
| `identity fold` | regenerate the views |
| `identity read current\|history [--all] [--days N]` | print a view |
| `identity check` | validate cards, entries and views |

`identity show <ID>` prints a lowercase aligned label block, a blank line and the card body:

```text
id:                PER…
created:           2026-12-10T17:25:34+08:00
display:           V.E.S.T.A.
kind:              persona
lease:             active (session-…)
latest succession: SUC…
```

`lease` is `dormant` when no session holds the identity and `active (<session>)` otherwise;
`latest succession` is `none` when no lease carries one. `identity check` prints the findings and
ends with `identity check: N problem(s)` (exit 1 when any).

## Succession sequence

The state protocol owns succession. Use this order:

```text
old session:
  state succession new --identity PER… --title "…"
  fill the succession
  identity release PER… --succession SUC…

new session:
  state succession accept SUC… --synthesis "…"
  identity assume PER… --succession SUC…
```

`identity release` records the succession ID but does not validate it.
`identity assume` after a release requires the same succession.

## Enablement

See the [optional-tool policy](../../docs/reference/optional-tools.md).

### Effects

- Adds the `identity` commands and the owner of `.agents/identity/`.
- Registers the state `succession` protocol: the state tool gains its commands,
  records and views. Applying or removing that registration changes the state
  views; run `state fold` when it changes and `state check` after.
- `identity fold` creates `.agents/identity/` and its generated `current.md` and
  `history.md`; `identity new` writes the first persona card. Enabling creates no
  persona and no lease, requires no existing persona, and leaves the session
  anonymous.
- Persona cards and lease entries are authored data. `history_days` bounds the
  generated history window.
- Disabling removes the commands and the state `succession` registration, but
  leaves cards, lease entries and the area on disk. If `.agents/state/entries/`
  contains any `SUC…` succession record, that record refers to a protocol that
  is no longer registered and `state check` fails until the owner resolves it;
  do not disable in that state without a deliberate decision.

### Enable

After the owner explicitly chooses to enable it, set:

```toml
[tools.identity]
enabled = true
history_days = 30
```

Then run, in order:

```text
python tools/tools.py state fold
python tools/tools.py identity fold
python tools/tools.py state check
python tools/tools.py identity check
python tools/tools.py check
```

Enabling does not create a persona or lease: do not run `identity new` or
`identity assume` as part of enablement.

After enabling, creating or assuming a persona is governed by the
[identity-lifecycle skill](../../.agents/skills/identity-lifecycle/SKILL.md);
it is not part of enablement and is used only when the owner asks.

### Verify

- `python tools/tools.py spec` lists the identity commands and the state
  succession commands.
- `.agents/identity/current.md` and `.agents/identity/history.md` exist;
  `python tools/tools.py identity read current` shows no active lease (the
  session is anonymous); with no cards, `python tools/tools.py identity list`
  prints `identity: no identities`.
- `python tools/tools.py identity check`, `python tools/tools.py state check` and
  `python tools/tools.py check` exit 0.
- Before a later `identity assume`, confirm the session binding with
  `python tools/tools.py host check` and read its `session.id` row; do not create
  a synthetic record to prove it.
- A failure signal is a missing view, a check problem, or identity/succession
  absent from `spec` after the config edit and folds.

### Disable and roll back

First check whether `.agents/state/entries/` contains any `SUC…` succession
records:

- If it does, do not simply disable identity: the succession records would refer
  to a protocol that is no longer registered and `state check` would fail. Keep
  identity enabled, or make a deliberate data/protocol decision with the owner;
  there is no automatic migration or cleanup.
- If it does not, set `enabled = false` under `[tools.identity]` (keeping the
  other settings), then run `state fold`, `state check` and `check`:

  ```toml
  [tools.identity]
  enabled = false
  ```

  The commands and succession registration are removed; cards, lease entries and
  the area remain on disk unless the owner deliberately removes them. Disabling
  never deletes them.

Re-enabling follows the **Enable** steps again. If any lease is active or any
card matters for continuity, use the identity-lifecycle skill to release or
transfer deliberately; treat disabling as an ownership decision, not a rollback.
