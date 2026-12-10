# identity

Identity is the optional tool that gives a session one persistent, named
identity and records which session currently holds it. It is not state, memory
or tmp.

## Model

```text
identity   durable actor: PER ID and a persona card
session    one host conversation
lease      which session holds an identity; recorded as LSE entries
succession state-owned protocol for continuity; identity is its client
```

`identity` does not import `state`. It records succession IDs and leaves their
contents to `workspace state check`; `identity check` validates the cards,
lease entries and generated views only.

## Area

```text
.agents/identity/            created when the tool is enabled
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

The file name is the ID. A card has no ID inside it. A lease entry repeats
`id` in frontmatter so its shape is self-checking.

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

- One H1, one optional italic gloss, ordered H2 sections.
- Section names, types and required state come from
  `tools/identity/kinds/persona/kind.toml`; the engine does not hardcode them.
- `persona` uses paragraphs for Role/Voice/Overreach and bullets for
  Owns/Leaves/Anchors; Leaves items use `<decision> — <recipient>`.
- No tables, placeholders, frontmatter beyond `kind`, or extra sections.
- `persona` is the only built-in kind. Role presets are user content, not
  kinds; none are shipped.

### Kind manifest

```toml
schema = 1
kind = "persona"
prefix = "PER"
summary = "A named session identity with role, voice and anchors."
gloss = true

[[sections]]
name = "Role"
type = "paragraph"
required = true
summary = "What this identity is responsible for."
```

`type` is `paragraph`, `bullets` or `recipient-bullets`. The engine renders the
skeleton, validates sections and leaves kind-specific code out of the engine.

## Lease entry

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
- `at` is the authoritative local time with microseconds; two transfers in the
  same second therefore keep their order.
- The entry fields are declared in `tools/identity/lease.toml`; the engine
  validates the manifest shape rather than a hardcoded field list.
- `from`/`to` decide the transfer type:

| Type | from | to | succession | reason |
|---|---|---|---|---|
| assume | null | session | optional | null |
| release | session | null | required SUC | null |
| takeover | session | session | optional | required |

- A session holds at most one identity; an identity has at most one active
  session.

## Views

`workspace identity fold` writes:

- `current.md`: active leases and counts;
- `history.md`: lease transfers whose `at` date is inside
  `[tools.identity].history_days`, plus total counts.

`workspace identity read history --all` shows every transfer; `--days N`
overrides the window. `current.md` and `history.md` are generated; do not edit
them.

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

```toml
[tools.identity]
enabled = true
history_days = 30
```

The public default is disabled. Enabling identity also registers the state
succession protocol. After enabling, run `state fold` (the protocol set
changed), then `identity fold`; run both checks before use.
