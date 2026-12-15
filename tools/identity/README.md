# identity — optional session identity

Identity gives a session one persistent, named identity and records which
session currently holds it. It is not state, memory or tmp.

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

The area is created when the tool is enabled; the public template does not seed
it.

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
succession protocol. After enabling, run `state fold` (the protocol set changed),
then `identity fold`; run both checks before use.
