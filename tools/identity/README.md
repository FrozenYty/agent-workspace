# identity — optional roles and tenure

Identity gives a role a durable charter and records who holds it. A role card is pure
charter; each role has exactly one tenure record whose append-only `Events` log records
appointments, offers, acceptances, withdrawals, releases and recoveries. The current holder and
office state are derived from that log. Identity is not state, memory or tmp, and it needs no
plugin, daemon, hook, heartbeat or harness-specific injection.

Identity is optional. Enabling it creates no role, tenure record or tenure event; a session is
anonymous until it assumes a role.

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
validates role cards, tenure records, the replayed office state and the generated views on the
final tree. There is no separate optional identity closure step to run or report.

If this session changed a role card, a tenure event or an identity view, meet the
[identity-lifecycle skill](../../.agents/skills/identity-lifecycle/SKILL.md) `Done when` conditions
before reporting: read the current view or brief, run the affected folds or checks, and confirm
the role state and history match. Those are task actions, not finish steps. If you only read the
brief at startup and changed nothing, aggregate `check` is enough. Report a failed check problem
to the owner and follow this README; do not skip it or claim success.

## Model

```text
role card      PER…md; pure charter authored by the owner
session        one host conversation; anonymous until it holds a role
tenure record  TEN…md; the role's one append-only office log; current state is its replay
handoff        HND…md; state-owned work continuation referenced by an offer
```

- A **role card** says what the role is, how it speaks, what it owns and leaves, how it
  overreaches and what anchors it. It has no holder, state, history, links or generated content,
  and it never grows with tenure.
- A **tenure record** is bound to exactly one role and owns its complete office history. The
  record body is the append-only `Events` log: one line per event, in the order the events
  happened. The record ID (TEN ID) is the role's tenure address; there is no separate event ID.
  `at` is display, audit and history-window data; within a record, line order is authoritative.
- **One role, one tenure record.** `identity new` creates the PER card and its empty TEN record
  together. A missing, duplicate or orphan tenure record fails `identity check`; the old
  event-per-file tenure layout is not a valid record and has no compatibility reader.
- **Routing happens on read**, never by writing history or state back into the card.
  `identity brief` routes session → tenure record → current state → charter; `identity show`
  routes role → card plus a generated route block; `identity read current|history` and
  `identity history <PER>` route by PER/TEN ID.
- **State owns handoffs.** Identity does not import state and checks handoff IDs only for format;
  aggregate `check` owns the cross-area rule that an offer's handoff exists, has protocol
  `handoff`, and was written by the offering holder. Identity never writes a second work brief.
- **Sessions are host bindings.** A session value is the host's session ID, used verbatim and
  registered in `.agents/sessions.md`; identity neither allocates it nor requires a prefix. Every
  event's actor session must name a registered session.

The office state is derived by replaying each role's log in line order:

- `vacant` — no session holds the role;
- `active` — one session holds the role and there is no open offer;
- `offered` — one session holds the role and one successor offer is open.

The matrix, guards and invariants are in [stm.md](stm.md). Each TEN record is replayed
independently in line order. One role has at most one holder; a role has at most one open offer;
in the derived office one session holds at most one role. Command admission refuses a second
binding before appending, and replay rejects a derived office where one session holds two roles.
There is no cross-record event sequence, so independent TENs are not ordered against each other
for a historical overlap check; `at` orders only the global history projection. A session is never
forced to keep a role and no role is forced to acquire a holder. A holder action (`offer`,
`withdraw`, `release`) must come from the current holder; a successor action (`assume`, `accept`,
`recover`) must come from an unbound session. `accept` closes the current offer and replaces the
holder in one event; `withdraw` closes the current offer and keeps the holder.

`active` means the record names a holder; it does not prove that the session is alive. There is no
TTL, heartbeat, automatic expiry, automatic release or automatic transfer. `recover` is the
explicit forced path for an absent or uncooperative holder: it requires a reason, and `forced` is
derived from the `recover` verb rather than stored as a field. The owner's authorization is an
instruction-level fact; the file tools cannot authenticate the owner, so neither a check nor a
record proves that the owner issued the command.

## Area

The public template does not seed this area. When identity is enabled, `identity fold` creates the
area and its generated views; `identity new` writes the first role card and its empty tenure
record. The area contains only these paths:

```text
.agents/identity/
├── roles/       PER…md pure role charters
├── tenures/     TEN…md one append-only tenure record per role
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

The file name is the ID. A role card has no `id` field; a tenure record repeats `id` in
frontmatter so its shape is self-checking. A role's TEN ID stays the same for its whole life:
`identity assume`, `offer`, `accept`, `withdraw`, `release` and `recover` all print that role's
TEN ID. Events have no IDs of their own; when diagnosis needs a reference, use the TEN ID and the
event's line ordinal. `HND` IDs belong to state; an offer text is exactly one HND ID.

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
- No tables, Markdown links (inline, reference or autolink), raw HTML links, generated lines,
  headings below H2 (including indented or Setext forms), fill placeholders, frontmatter beyond
  `kind`, or extra sections.
- `persona` is the only built-in kind. Role names are authored content, not kinds; no role
  templates ship.
- The card is bounded to role-specific charter. Work state belongs in a handoff; office history
  belongs in the role's tenure record; general workspace rules belong in `AGENTS.md` or the
  handbook.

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

## Tenure record

[protocol.toml](protocol.toml) declares the `tenure` protocol and its two fields in canonical
order; [stm.md](stm.md) is the companion matrix; `tool.toml` declares `protocol = "protocol.toml"`.
The record shape is:

```markdown
---
id: TEN20261228T185945Z01SE
role: PER20261213T154313ZCZ85
---

# Tenure

## Events
<!-- generated by tools/identity; do not edit -->
- 2026-12-29T02:03:55+08:00 [session-95dc…] assume
- 2026-12-29T03:00:09+08:00 [session-95dc…] offer: HND20261229T025900ZABCD
- 2026-12-29T03:10:00+08:00 [session-5455…] accept: I accept the charter and handoff.
- 2026-12-31T12:43:57+08:00 [session-5455…] release: Project handover ended.
```

The frontmatter has exactly `id` and `role`, in that order. `id` equals the file name; `role`
names the PER card the record belongs to. The body has exactly the H1 `# Tenure` and the `## Events`
section with one generated marker. `# Tenure` is a stable record-type heading: the display name
belongs to the card and may change, while this record must remain append-only. There is no
`state`, `generation`, `holder`, `from`, `to`, `offer`, `handoff`, `written_by`, `synthesis`,
`reason` or `forced` field; all of those are derived by replay.

Each event is one line:

```text
- <at> [<session>] <verb>
- <at> [<session>] <verb>: <text>
```

`<at>` is a local RFC 3339 timestamp with an explicit offset. Within one record, line order is
the authoritative event order and `at` must be non-decreasing and not in the future. `<session>`
is the actor that performed the event and must be registered in the workspace session registry.
`<text>` is one line. The verbs and text rules are:

| Event | Text | Meaning |
|---|---|---|
| `assume` | forbidden | An unbound session takes a vacant role. |
| `offer` | exactly one HND ID | The current holder opens one successor offer against a written handoff. |
| `accept` | non-empty synthesis | An unbound, non-holder session accepts the open offer and becomes holder. |
| `withdraw` | non-empty reason | The current holder closes the open offer and stays holder. |
| `release` | non-empty reason | The current holder releases the role; it becomes vacant. |
| `recover` | non-empty reason | An unbound, non-holder session force-replaces the current holder. |

The derived fields are:

- actor = the event's `<session>`; `from` = holder before the event; `to` = holder after it;
- `offer` does not change the holder and opens the single offer; `withdraw` closes it unchanged;
- `accept` closes the open offer, adopts its handoff, and makes the actor holder;
- `release` clears the holder; `recover` replaces it and implies `forced` (`recover` is the only
  forced event); `assume` starts the first tenure;
- `synthesis` is the `accept` text; `reason` is the `withdraw`, `release` or `recover` text;
- no `generation` exists. A role has one record and at most one open offer, so an offer is closed
  by the next `accept` or `withdraw` event; there is no offer ID or event ID to reference.

`offer` requires an active role with no open offer, the current holder as actor, and a valid HND
ID. PER and TEN IDs must carry a valid non-future UTC creation time; HND offer IDs must carry a
valid UTC time; every suffix must be Crockford base32; record text must decode as strict UTF-8.
`assume` requires a vacant role, an unbound actor and no text. `accept` and `recover` require
an open/active role respectively and an unbound actor that is not the current holder. `withdraw`
requires the current holder and an open offer; `release` requires the current holder and no open
offer. `identity check` validates every event's grammar, actor registration, timestamp, text rule
and replay guard; it does not inspect the state area. Aggregate `check` separately verifies that
each offer's handoff exists, has protocol `handoff`, and was written by the same writer as the
offer.

The log is append-only: tool commands add one complete event line to the end of the record and
never edit, reorder or delete earlier lines. `at` orders the global history projection but never
overrides line order inside a record. The generated history window is
`[tools.identity].history_days`; all events remain on disk.

## Views

`python tools/tools.py identity fold` writes two generated Markdown tables using the shared
`lib.table_row` grammar (see [view-format](../../docs/reference/view-format.md)):

- `current.md`: `## Active roles` when any role has a holder, with
  `| Role | Persona | Holder | Tenure | Since |`; rows are PER ID ascending. Each row shows the
  current holder, the role's TEN ID and the current effective event's `at` in `Since`.
  `## Open offers` when any offer is open, with
  `| Role | Persona | From | Handoff | Offered |`; rows are PER ID ascending. Each section is
  omitted when empty; no header-only table is written. `## Counts` has `Roles` (all role cards),
  `Active` (roles with a holder, including offered roles), `Open offers`, and `Vacant` (roles
  without a holder).
- `history.md`: `## Tenures` when events fall inside the window, with
  `| Event | Tenure | Role | Persona | From → To | At |`; all events in the window, including
  open offers, are sorted by `at` ascending, then TEN ID ascending, then event line order.
  `Tenure` shows the role's TEN ID, so a role's events repeat that ID. `From → To` uses
  code-formatted session endpoints, with `vacant` plain when the role has no holder before or
  after the event. `offer` and `withdraw` leave the holder unchanged, so their transition shows
  the same session on both sides; `release` ends at `vacant`. `## Counts` reports `Assumes`,
  `Offers`, `Accepts`, `Withdrawals`, `Releases` and `Recoveries` for all stored events. Without
  `--all`, the header carries `Window: last N days.` and `X shown; Y events total.`; the window
  uses `at`'s local date with `0 <= (today - date(at)).days < N`. `--all` prints
  `All tenure events.` and shows every event. The section is omitted when no event is visible; no
  header-only table is written.

`identity read [current|history]` prints the generated view; `identity read history --all` or
`--days N` renders the same view with an explicit window without rewriting it. `--all` and
`--days` are mutually exclusive and apply only to history. `identity history <PER>` prints one
line per event in that role's record, in line order, with event, derived transition, `at` and any
handoff/reason/synthesis fields (`recover` adds `forced=true`); it is a command view, not a file.
`identity show <PER>` prints a generated route block followed by the card body for any role;
`identity brief` is the session route and prints a card only to its holder. Generated views are
never hand-edited. The presentation is
[ADR 0051](../../docs/decisions/0051-generated-record-views-are-tables.md); the office model is
[ADR 0053](../../docs/decisions/0053-roles-hold-tenure-events.md); the one-record-per-role revision
is [ADR 0054](../../docs/decisions/0054-tenure-is-one-role-log.md).

## Commands

| Command | Purpose | Output |
|---|---|---|
| `identity new --display "…"` | Create a vacant PER role card skeleton and its empty tenure record (owner request). | Bare PER ID. |
| `identity brief` | Read-only startup 15: route this session to its role charter or report anonymous/no-session. | Brief block; holder sees the full card. |
| `identity assume <PER>` | An unbound session takes a vacant role. | Bare TEN ID. |
| `identity offer <PER> --handoff HND…` | The current holder opens a successor offer referencing a handoff. | Bare TEN ID. |
| `identity accept <PER> --synthesis "…"` | An unbound, non-holder session accepts the open offer and becomes holder. | Bare TEN ID. |
| `identity withdraw <PER> --reason "…"` | The current holder withdraws the open offer; the holder is unchanged. | Bare TEN ID. |
| `identity release <PER> --reason "…"` | The current holder releases the role, leaving it vacant. | Bare TEN ID. |
| `identity recover <PER> --reason "…"` | An unbound, non-holder session force-replaces the current holder with a recorded reason; the event implies `forced`. | Bare TEN ID. |
| `identity show <PER>` | Print one role's generated route block and current card body. | Route block + card. |
| `identity list` | List every role with its created time, persona and derived state. | One line per role; `identity: no roles` when empty. |
| `identity history <PER>` | Print every tenure event for one role. | Event lines in record line order. |
| `identity read [current\|history] [--all] [--days N]` | Print a generated view; `--all`/`--days` apply to history. | Current or history view. |
| `identity fold` | Regenerate `current.md` and `history.md`. | Fold confirmation. |
| `identity check` | Validate cards, tenure records, replay and views. Also run by aggregate `check`. | Findings + `identity check: N problem(s)`. |

Every tenure-event command prints the role's bare TEN ID; because the TEN record belongs to the
role, all subsequent events for that role print the same TEN ID. `identity new` prints only the
bare PER ID. `new` creates a role without a session binding and `fold` regenerates views without
one; `assume`, `offer`, `accept`, `withdraw`, `release` and `recover` require the current session
binding. Usage errors exit 2; refusals (role not vacant, not the holder, no open offer, already
bound, etc.) exit 3. `identity new` creates both the card skeleton and the empty TEN record; the
card contains fill placeholders until the owner authors it, and `identity assume` refuses an
invalid card while `identity check` reports it. `identity new` refuses a display name that cannot
form a pure H1 (non-English or containing Markdown/HTML links) before writing either file.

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

followed by a blank line and the card body unchanged. When an offer is open, `open offer` reads
`from session-…, handoff HND…`; `identity brief` uses the same wording and an anonymous brief
lists `open offer: <PER>  <Persona>  — <from> → pending`. `identity history <PER>` prints lines
such as
`TEN…  accept  session-… -> session-…  2026-12-29T01:04:03+08:00  handoff=HND…  synthesis=…`
(`offer` and `withdraw` print the unchanged holder on both sides; `release` ends at `vacant`); an
empty role prints `identity: no tenure events`. `identity list` prints one line per role with the
DERIVED state (`vacant`, `active (session-…)` or `offered (session-…)`) sorted by PER ID.

## Checks

`identity check` (exit 1 on any problem, printing `identity check: N problem(s)` and exiting 0
otherwise) validates:

- `.agents/identity/` placement: the area, `roles/` and `tenures/` must be directories; only
  `roles/`, `tenures/`, `current.md` and `history.md` are allowed; unknown, legacy or unreadable
  entries are `PLACE-1`/`PARSE-1` problems;
- role cards: PER filename/prefix, exactly `kind: persona`, one H1 and optional gloss, the six
  required sections in order and type, recipient format, no tables/Markdown or HTML
  links/generated lines/extra or Setext headings/fill placeholders/non-English, a valid Crockford
  UTC ID, strict UTF-8, and no duplicate frontmatter key;
- tenure records: TEN filename/ID, exact two-field set/order (`id`, `role`), a role that exists,
  exactly one record per role and no missing, duplicate or orphan pairing, the exact H1
  `# Tenure`, sole `Events` section and one marker before the event lines, well-formed event
  lines, valid verb text rules, registered actor sessions, valid local timestamps not in the
  future and non-decreasing within the record, valid UTC/Crockford record IDs and strict UTF-8;
  duplicate frontmatter keys fail parsing;
- replay in record line order: the office matrix, holder/actor guards, at most one open offer and
  its closure, one holder per role, and a derived office binding each session to at most one role;
  no stored state or generation exists;
- generated views: `current.md` and `history.md` match a fresh render (ignoring only the
  generation line).

Aggregate `check` additionally runs the cross-area contract in `tools/check/checks/identity_links.py`:
every `offer` line's handoff must name an existing state handoff, have protocol `handoff`, and have
`written_by` equal to the offer event's actor session. `identity check` itself does not import
state and cannot prove liveness or owner authentication. A green check proves the records and
views are consistent; it does not prove that a model adopted a charter. Real-session behavior is
evaluated separately as a manual acceptance, not as a CI gate.

`identity new`, every tenure mutation, `fold`, `read` and `check` take an advisory cross-process
lock at `tmp/cache/identity/identity.lock`. Concurrent transitions therefore serialize: the loser
re-reads the role state and receives the normal refusal; `read` and `check` do not observe a
half-written fold. `brief`, `show`, `list` and `history` read the authored records directly and do
not take the lock; if `identity new` is between publishing its card and TEN files, those read-side
routes retry briefly before refusing, so a reader does not normally observe a half-published
role pair. The lock file is disposable runtime output under `tmp/cache`, never an authored record;
lock contention exits 2 with `identity: write lock unavailable`. Commands that read office state
refuse structurally invalid areas, roles or tenure records with exit 3 and point to `identity
check`; they do not crash with an internal error.

## Enablement

See the [optional-tool policy](../../docs/reference/optional-tools.md).

### Effects

- Adds the `identity` commands and owns `.agents/identity/`.
- Adds read-only startup step 15 `identity brief` between `state read` and `handbook routes`.
  It adds no finish row: aggregate `check` at order 10 runs `identity check`.
- Registers no state protocol. State keeps only task and handoff; identity tenure is its own
  protocol. Identity does not import state.
- `identity fold` creates `.agents/identity/` and its generated `current.md` and `history.md`;
  `identity new` writes the first role card and its empty tenure record. Enabling creates no role,
  charter, tenure record, event, handoff or session binding; sessions stay anonymous.
- Role cards and tenure records are authored/append-only data. One TEN record belongs to each role;
  `history_days` bounds only the generated history window, and all events remain on disk.
- Disabling removes the commands and the startup 15 row; it does not delete cards, tenure records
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
state protocol. Role cards, tenure records and the generated views remain on disk unless the owner
deliberately removes them; disabling never deletes them. Aggregate `check` no longer runs
`identity check` while disabled, and no legacy conversion or cleanup is performed.

Re-enabling follows the **Enable** steps again. If any role matters for continuity, use the
identity-lifecycle skill to keep, offer or release it deliberately; treat disabling as an
ownership decision, not a rollback.
