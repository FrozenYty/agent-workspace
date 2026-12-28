# identity — optional roles and tenure

Identity gives a role a durable charter and records who holds it. A role card is pure
charter; append-only tenure events record appointments, offers, acceptances, withdrawals,
releases and recoveries. The current holder and role state are derived from those events.
Identity is not state, memory or tmp, and it needs no plugin, daemon, hook, heartbeat or
harness-specific injection.

Identity is optional. Enabling it creates no role and no tenure event; a session is anonymous
until it assumes a role.

## Start

`identity brief` is optional-tool startup step 15 when identity is enabled: `python tools/tools.py
startup` prints `python tools/tools.py identity brief` at order 15 with this owner pointer. Run
the command and read its output before acting. It is read-only, takes no arguments and does not
require a session binding; it routes the current session, when bound, to its role.

- **Holder:** the brief prints the role's complete current charter plus an adoption instruction.
  Adopt that charter: let Voice, Owns, Leaves, Overreach and Anchors shape how you act and decide.
  The charter is a stewardship role, not tool permission. Re-run `identity brief` after context
  compaction or a long gap.
- **Anonymous session:** the brief prints `role: none` and `state: anonymous`, lists current
  holders and open offers without printing any other role's charter, and tells you not to claim or
  represent a role. An anonymous session is valid; do not invent a role or a holder.
- **No session binding:** the brief prints `role: none` and `state: no-session` with the same
  role overview; it never fabricates a holder.

Report whether this session holds a role, is anonymous, or has no session. Startup never creates a
role, assumes a role, offers, accepts, withdraws, releases, recovers or folds views. Load the
[identity-lifecycle skill](../../.agents/skills/identity-lifecycle/SKILL.md) when work involves
creating or changing a role charter or a tenure event; those actions need an explicit owner request
and are task-triggered, not startup steps. A failed startup step is reported to the owner and
followed in this README; do not skip it or claim success.

## Finish

Identity has no dedicated finish step: `python tools/tools.py finish` does not add an identity
row. While identity is enabled, aggregate `check` at order 10 runs `identity check`, which
validates role cards, tenure events, the replayed office state and the generated views on the
final tree. There is no separate optional identity closure step to run or report.

If this session changed a role card, a tenure event or an identity view, meet the
[identity-lifecycle skill](../../.agents/skills/identity-lifecycle/SKILL.md) `Done when` conditions
before reporting: read the current view or brief, run the affected folds or checks, and confirm
the role state and history match. Those are task actions, not finish steps. If you only read the
brief at startup and changed nothing, aggregate `check` is enough. Report a failed check problem
to the owner and follow this README; do not skip it or claim success.

## Model

```text
role card     PER…md; pure charter authored by the owner
session       one host conversation; anonymous until it holds a role
tenure event  TEN…md; one immutable office event; current state is its replay
handoff       HND…md; state-owned work continuation referenced by an offer
```

- A **role card** says what the role is, how it speaks, what it owns and leaves, how it
  overreaches and what anchors it. It has no holder, state, history, links or generated content,
  and it never grows with tenure.
- A **tenure event** says who did what, when, to which role and for which generation. The
  authoritative event order is TEN ID ascending; `at` is display, audit and history-window data,
  not a sort key. There is no record-level `state` and no `resolved_at`: each TEN records exactly
  one event and is never changed or deleted.
- **Routing happens on read**, never by writing history or state back into the card.
  `identity brief` routes session → current tenure → charter; `identity show` routes role → card
  plus a generated route block; `identity read current|history` and `identity history <PER>`
  route by PER/TEN ID.
- **State owns handoffs.** Identity does not import state and checks handoff IDs only for format;
  aggregate `check` owns the cross-area rule that an offer's handoff exists, has protocol
  `handoff`, and was written by the offering holder. Identity never writes a second work brief.
- **Sessions are host bindings.** A session value is the host's session ID, used verbatim and
  registered in `.agents/sessions.md`; identity neither allocates it nor requires a prefix. Every
  non-null `from`, `to` and `written_by` must name a registered session.

The office state is derived from all tenure events in TEN ID order:

- `vacant` — no session holds the role;
- `active` — one session holds the role and there is no open offer;
- `offered` — one session holds the role and one successor offer is open.

The matrix, guards and invariants are in [stm.md](stm.md). One role has at most one holder; one
session holds at most one role; a role has at most one open offer. A session is never forced to
keep a role and no role is forced to acquire a holder. A holder action (`offer`, `withdraw`,
`release`) must come from the current holder; a successor action (`assume`, `accept`, `recover`)
must come from an unbound session. `accept` closes the offer and replaces the holder in one event.

`active` means the record names a holder; it does not prove that the session is alive. There is no
TTL, heartbeat, automatic expiry, automatic release or automatic transfer. `recover` is the
explicit forced path for an absent or uncooperative holder: it requires a reason and records
`forced: true`. The owner's authorization is an instruction-level fact; the file tools cannot
authenticate the owner, so neither a check nor a record proves that the owner issued the command.

## Area

The public template does not seed this area. When identity is enabled, `identity fold` creates the
area and its generated views; `identity new` writes the first role card. The area contains only
these paths:

```text
.agents/identity/
├── roles/       PER…md pure role charters
├── tenures/     TEN…md immutable tenure events
├── current.md   generated: active roles and open offers
└── history.md   generated: tenure events inside the history window
```

`roles/` and `tenures/` appear when their first record is written. There is no legacy archive or
compatibility directory; an unknown entry under `.agents/identity/` is a `PLACE-1` check problem.

## IDs

```text
PER + UTC YYYYMMDDTHHMMSSZ + four Crockford characters
TEN + UTC YYYYMMDDTHHMMSSZ + four Crockford characters
```

The file name is the ID. A role card has no `id` field; a tenure event repeats `id` in
frontmatter so its shape is self-checking. `HND` IDs belong to state; `HND` is referenced by an
offer and must be a valid HND ID.

## Role card

```markdown
---
kind: persona
---

# V.E.S.T.A.

*Optional one-line gloss.*

## Role

What this role exists to do.

## Owns

- a decision this role holds.

## Leaves

- a decision — the recipient.

## Voice

How this role speaks and works.

## Overreach

How this role tends to overstep, and the correction.

## Anchors

- a first-person commitment.
```

The section names, types and required state are declared in
[kinds/persona/kind.toml](kinds/persona/kind.toml); the engine does not hardcode them.
`gloss = true` allows one optional italic line between the H1 and the first section.

- The H1 is the display name and must be the first content after the frontmatter.
- `Role`, `Voice` and `Overreach` are paragraphs; `Owns`, `Leaves` and `Anchors` are bullets.
- Every `Leaves` item uses `<decision> — <recipient>` with both sides non-empty.
- No tables, Markdown links, generated lines, headings below H2, fill placeholders, frontmatter
  beyond `kind`, or extra sections.
- `persona` is the only built-in kind. Role names are authored content, not kinds; no role
  templates ship.
- The card is bounded to role-specific charter. Work state belongs in a handoff; office history
  belongs in tenure events; general workspace rules belong in `AGENTS.md` or the handbook.

A card is a role charter, not a policy manual. Write `Owns` as decisions this role makes among
real alternatives, `Leaves` as boundaries with a real recipient, `Voice` as observable habits,
`Overreach` as a specific failure and its correction, and `Anchors` as short first-person
commitments. Aim for roughly 250–400 words and 3–5 items per list; general rules belong in
`AGENTS.md` or the handbook, and procedures belong in skills and owner READMEs. The
[card writing reference](../../.agents/skills/identity-lifecycle/references/card.md) owns the
section-by-section guidance, weak/strong examples and writing tests.

A role card is owner-authored and its edits take effect immediately. There is no card hash,
version field or per-edit holder acceptance: `identity brief` always reads the current card and git
keeps the content history. A role that no longer fits is edited or left vacant; its charter is not
a place to append tenure history.

## Tenure events

[protocol.toml](protocol.toml) declares the `tenure` protocol and its 13 fields in canonical order;
[stm.md](stm.md) is the companion matrix; `tool.toml` declares `protocol = "protocol.toml"`.
The field set and event rules are:

| Order | Field | Type | Meaning |
|---:|---|---|---|
| 1 | `id` | TEN ID | Equals the file name; also gives the authoritative event order. |
| 2 | `role` | PER ID | The role this event belongs to; route key. |
| 3 | `event` | enum | `assume`, `offer`, `accept`, `withdraw`, `release` or `recover`. |
| 4 | `generation` | positive integer | The role tenure number; see below. |
| 5 | `from` | session / null | The holder before the event; null only for `assume`. |
| 6 | `to` | session / null | The holder after the event; null for `offer`, `withdraw`, `release`. |
| 7 | `offer` | TEN ID / null | The open offer closed by `accept`/`withdraw`; null otherwise. |
| 8 | `handoff` | HND ID / null | Required only for `offer`; resolved through `offer` on accept. |
| 9 | `written_by` | session | The actor: equals `from` for holder actions, `to` for successor actions. |
| 10 | `synthesis` | text / null | The accepting session's restatement; required only for `accept`. |
| 11 | `reason` | text / null | Required only for `withdraw`, `release`, `recover`. |
| 12 | `forced` | boolean | `true` only for `recover`; `false` otherwise. |
| 13 | `at` | timestamp | Local RFC 3339 time with offset; display, audit and window only. |

All 13 fields are present in every event; inapplicable fields are `null` (`forced` is `false`).
The event-specific rules are:

| event | from | to | offer | handoff | synthesis | reason | forced |
|---|---|---|---|---|---|---|---|
| `assume` | null | actor | null | null | null | null | false |
| `offer` | holder | null | null | **required HND** | null | null | false |
| `accept` | holder | actor | **required open offer** | null | **required text** | null | false |
| `withdraw` | holder | null | **required open offer** | null | null | **required text** | false |
| `release` | holder | null | null | null | null | **required text** | false |
| `recover` | holder | actor | null | null | null | **required text** | true |

`written_by` names the actor: `offer`, `withdraw` and `release` equal `from`; `assume`, `accept`
and `recover` equal `to`. `offer`, `withdraw` and `release` require the current holder; `assume`,
`accept` and `recover` require an unbound actor, and `accept`/`recover` also require that the
actor is not the current holder. `offer` requires a handoff HND ID, and `identity check` validates
each event's fields and shape (including required handoffs and `written_by`); it does not inspect
the state area. Aggregate `check` separately verifies that each offer's handoff exists, has
protocol `handoff`, and was written by the same writer as the offer.

**Order and generation.** Events replay and display in ascending TEN ID order. `at` never decides
order; it is used for the display value and the history window only. Effective events (`assume`,
`accept`, `release`, `recover`) carry generations `1, 2, 3, …` in replay order. An `offer` and the
withdraw that closes it carry the next generation (`current + 1`); withdraw does not consume that
number, so a later offer can reuse it. `accept` must carry the same generation as the open offer
it closes. This makes a generation identify the tenure an offer proposes, not the number of
offers.

Example event:

```markdown
---
id: TEN20261228T170403Z0103
role: PER20261228T170403Z0102
event: accept
generation: 2
from: session-…
to: session-…
offer: TEN20261228T170000Z0001
handoff: null
written_by: session-…
synthesis: I accept the stewardship and this handoff.
reason: null
forced: false
at: 2026-12-29T01:04:03+08:00
---

# Tenure — accept — PER20261228T170403Z0102
```

The body is exactly that H1. A tenure event is immutable; records are never deleted or rewritten.
The generated history window is `[tools.identity].history_days`; all events remain on disk.

## Views

`python tools/tools.py identity fold` writes two generated Markdown tables using the shared
`lib.table_row` grammar (see [view-format](../../docs/reference/view-format.md)):

- `current.md`: `## Active roles` when any role has a holder, with
  `| Role | Persona | Holder | Tenure | Since |`; rows are PER ID ascending. Each row shows the
  current holder, the effective event and its `at`. `## Open offers` when any offer is open, with
  `| Role | Persona | From | Handoff | Offered |`; rows are PER ID ascending. Each section is
  omitted when empty; no header-only table is written. `## Counts` has `Roles` (all role cards),
  `Active` (roles with a holder, including offered roles), `Open offers`, and `Vacant` (roles
  without a holder).
- `history.md`: `## Tenures` when events fall inside the window, with
  `| Event | Tenure | Role | Persona | From → To | At |`; all events in the window, including
  open offers, are sorted by TEN ID ascending. `From → To` uses code-formatted session endpoints;
  `vacant` and `—` stay plain. `## Counts` reports `Assumes`, `Offers`, `Accepts`, `Withdrawals`,
  `Releases` and `Recoveries` for all stored events. Without `--all`, the header carries
  `Window: last N days.` and `X shown; Y events total.`; the window uses `at`'s local date with
  `0 <= (today - date(at)).days < N`. `--all` prints `All tenure events.` and shows every event.
  The section is omitted when no event is visible; no header-only table is written.

`identity read [current|history]` prints the generated view; `identity read history --all` or
`--days N` renders the same view with an explicit window without rewriting it. `--all` and
`--days` are mutually exclusive and apply only to history. `identity history <PER>` prints one
event line per TEN in TEN ID order with event, transition, `at` and any offer/handoff/reason/
synthesis fields (`recover` adds `forced=true`); it is a command view, not a file.
`identity show <PER>` prints a generated route block followed by the card body for any role;
`identity brief` is the session route and prints a card only to its holder. Generated views are
never hand-edited. The presentation is
[ADR 0051](../../docs/decisions/0051-generated-record-views-are-tables.md); the office model is
[ADR 0053](../../docs/decisions/0053-roles-hold-tenure-events.md).

## Commands

| Command | Purpose | Output |
|---|---|---|
| `identity new --display "…"` | Create a vacant PER role card skeleton (owner request). | Bare PER ID. |
| `identity brief` | Read-only startup 15: route this session to its role charter or report anonymous/no-session. | Brief block; holder sees the full card. |
| `identity assume <PER>` | An unbound session takes a vacant role. | Bare TEN ID. |
| `identity offer <PER> --handoff HND…` | The current holder opens a successor offer referencing a handoff. | Bare TEN ID. |
| `identity accept <PER> --synthesis "…"` | An unbound, non-holder session accepts the open offer and becomes holder. | Bare TEN ID. |
| `identity withdraw <PER> --reason "…"` | The current holder withdraws the open offer; the holder is unchanged. | Bare TEN ID. |
| `identity release <PER> --reason "…"` | The current holder releases the role, leaving it vacant. | Bare TEN ID. |
| `identity recover <PER> --reason "…"` | An unbound, non-holder session force-replaces the current holder with a recorded reason; records `forced: true`. | Bare TEN ID. |
| `identity show <PER>` | Print one role's generated route block and current card body. | Route block + card. |
| `identity list` | List every role with its created time, persona and derived state. | One line per role; `identity: no roles` when empty. |
| `identity history <PER>` | Print every tenure event for one role. | Event lines in TEN ID order. |
| `identity read [current\|history] [--all] [--days N]` | Print a generated view; `--all`/`--days` apply to history. | Current or history view. |
| `identity fold` | Regenerate `current.md` and `history.md`. | Fold confirmation. |
| `identity check` | Validate cards, tenure events, replay and views. Also run by aggregate `check`. | Findings + `identity check: N problem(s)`. |

New-event commands print only the bare TEN ID; `identity new` prints only the bare PER ID. `new`
creates a role without a session binding and `fold` regenerates views without one;
`assume`, `offer`, `accept`, `withdraw`, `release` and `recover` require the current session
binding. Usage errors exit 2; refusals (role not vacant, not the holder, no open offer, already
bound, etc.) exit 3. A new role skeleton contains fill placeholders until the owner authors it;
`identity assume` refuses an invalid card and `identity check` reports it.

`identity show <PER>` prints:

```text
role: PER…
persona: V.E.S.T.A.
created: 2026-12-10T17:25:34+08:00
kind: persona
state: active
holder: session-…
tenure: TEN…
since: 2026-12-10T17:25:34+08:00
open offer: none
handoff: none
history: identity history PER…
```

followed by a blank line and the card body unchanged. `identity history <PER>` prints lines such as
`TEN…  accept  session-… -> session-…  2026-12-29T01:04:03+08:00  offer=TEN…  synthesis=…`; an
empty role prints `identity: no tenure events`. `identity list` prints one line per role with the
DERIVED state (`vacant`, `active (session-…)` or `offered (session-…)`) sorted by PER ID.

## Checks

`identity check` (exit 1 on any problem, printing `identity check: N problem(s)` and exiting 0
otherwise) validates:

- `.agents/identity/` placement: only `roles/`, `tenures/`, `current.md` and `history.md` are
  allowed; unknown or legacy entries are `PLACE-1` problems;
- role cards: PER filename/prefix, exactly `kind: persona`, one H1 and optional gloss, the six
  required sections in order and type, recipient format, no tables/links/generated lines/
  extra headings/fill placeholders/non-English, and no duplicate frontmatter key;
- tenure events: TEN filename/ID, exact 13-field set/order, event-specific field rules, session
  references in the workspace registry, valid local timestamp not in the future, HND format, and
  H1/body shape; duplicate frontmatter keys fail parsing;
- replay in TEN ID order: the office matrix, holder/actor guards, one holder per role, one role
  per session, at most one open offer, offer closure, generation continuity, required text and
  `forced` semantics;
- generated views: `current.md` and `history.md` match a fresh render (ignoring only the
  generation line).

Aggregate `check` additionally runs the cross-area contract in `tools/check/checks/identity_links.py`:
every offer's `handoff` must name an existing state handoff, have protocol `handoff`, and have
`written_by` equal to the offer's writer. `identity check` itself does not import state and cannot
prove liveness or owner authentication. A green check proves the records and views are consistent;
it does not prove that a model adopted a charter. Real-session behavior is evaluated separately as
a manual acceptance, not as a CI gate.

`identity new`, every tenure mutation, `fold`, `read` and `check` take an advisory cross-process
lock at `tmp/cache/identity/identity.lock`. Concurrent transitions therefore serialize: the loser
re-reads the role state and receives the normal refusal; `read` and `check` do not observe a
half-written fold. `brief`, `show`, `list` and `history` read the authored records directly and do
not take the lock. The lock file is disposable runtime output under `tmp/cache`, never an authored
record; lock contention exits 2 with `identity: write lock unavailable`.

## Enablement

See the [optional-tool policy](../../docs/reference/optional-tools.md).

### Effects

- Adds the `identity` commands and owns `.agents/identity/`.
- Adds read-only startup step 15 `identity brief` between `state read` and `handbook routes`.
  It adds no finish row: aggregate `check` at order 10 runs `identity check`.
- Registers no state protocol. State keeps only task and handoff; identity tenure is its own
  protocol. Identity does not import state.
- `identity fold` creates `.agents/identity/` and its generated `current.md` and `history.md`;
  `identity new` writes the first role card. Enabling creates no role, charter, tenure event,
  handoff or session binding; sessions stay anonymous.
- Role cards and tenure events are authored/append-only data. `history_days` bounds only the
  generated history window; all events remain on disk.
- Disabling removes the commands and the startup 15 row; it does not delete cards, tenure events
  or generated views. Aggregate `check` no longer runs `identity check` while disabled. No
  compatibility or legacy layout is created or read.

### Enable

After the owner explicitly chooses to enable it, set:

```toml
[tools.identity]
enabled = true
history_days = 30
```

Then run, in order:

```text
python tools/tools.py identity fold
python tools/tools.py identity check
python tools/tools.py check
```

Enabling does not create or assume a role: do not run `identity new`, `identity assume` or any
tenure command as part of enablement. After enabling, creating or assuming a role follows the
[identity-lifecycle skill](../../.agents/skills/identity-lifecycle/SKILL.md) and only runs when
the owner asks.

### Verify

- `python tools/tools.py spec` lists only the identity commands described here; state lists only
  the task and handoff protocols.
- `python tools/tools.py startup` prints `identity brief` at order 15 with this README's `#start`
  pointer; `python tools/tools.py finish` has no identity row.
- `.agents/identity/current.md` and `.agents/identity/history.md` exist after `identity fold`;
  `identity read current` shows `- Roles: 0`, `- Active: 0`, `- Open offers: 0`, `- Vacant: 0`
  when no roles exist, and `identity list` prints `identity: no roles`.
- `identity brief` prints `state: anonymous` for a bound session that holds no role and
  `state: no-session` without a binding; it never prints a role card for an anonymous session.
- `python tools/tools.py identity check`, `python tools/tools.py state check` and
  `python tools/tools.py check` exit 0.
- Before a later `identity assume`, confirm the session binding with
  `python tools/tools.py host check` and read its `session.id` row; do not create a synthetic
  record to prove it.
- A failure signal is a missing view, a check problem, an identity/tenure absence from `spec`
  after config and folds, the startup row missing or pointing at the wrong owner, or a removed
  legacy directory appearing under `.agents/identity/`.

### Disable and roll back

Set `enabled = false` under `[tools.identity]` (keeping `history_days` and all other settings),
then run:

```toml
[tools.identity]
enabled = false
```

```text
python tools/tools.py check
```

The commands and startup 15 row disappear; state is unaffected because identity registers no
state protocol. Role cards, tenure events and the generated views remain on disk unless the owner
deliberately removes them; disabling never deletes them. Aggregate `check` no longer runs
`identity check` while disabled, and no legacy conversion or cleanup is performed.

Re-enabling follows the **Enable** steps again. If any role matters for continuity, use the
identity-lifecycle skill to keep, offer or release it deliberately; treat disabling as an
ownership decision, not a rollback.
