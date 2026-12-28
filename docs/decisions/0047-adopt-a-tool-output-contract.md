# 0047 — Adopt a tool output contract

- **Status:** Accepted
- **Date:** 2026-12-27
- **Supersedes:** —
- **Superseded by:** —

> Amends [ADR 0042](0042-version-surfaces-read-the-root-version.md): user-facing version surfaces
> now print the `v`-prefixed release tag (`workspace v0.5.0`, `spec.version` `"v0.5.0"`), the
> same spelling as `VERSION`, annotated tags and `update status`. The single-root-version and
> validation rules remain.
>
> Amends the notice cache, retry, silent-failure and Start clauses of
> [ADR 0046](0046-add-a-cached-update-notice.md); section 4 records the accepted reliability
> revision.
>
> Amends [ADR 0029](0029-memory-ranks-by-use-and-records-session-recalls.md) for the
> `memory search` miss only: a miss is now a successful empty result (`memory search: no
> matches`, stdout, exit 0), not a failed probe.
>
> Amended by [ADR 0048](0048-bound-update-retries-with-an-invocation-deadline.md): update network
> retry and invocation-deadline timing/config are added (`max_retries`, `total_timeout_seconds`).
> The output contract, notice cache, commands and Start instruction are unchanged.
>
> Amended by [ADR 0049](0049-explicit-startup-order.md): the Start-instruction clause is amended.
> AGENTS Start now runs the generated `startup` view; tool steps use their owner README
> `## Start`, and `tools/update/README.md` `## Start` owns the notice response rules. The
> statement above that the Start instruction is unchanged no longer describes the current Start
> contract; the output contract itself is unchanged.
>
> Amended by [ADR 0050](0050-two-phase-lifecycle.md): the root-view documentation now covers the
> symmetric `finish` view as well as `startup`. Streams, exit codes, event grammar, structured
> formats and version display are unchanged.
>
> Amended by [ADR 0053](0053-roles-hold-tenure-events.md): the label-block example is updated from
> the removed lease label to current identity labels (`state`, `holder`, `tenure`); the
> label-block contract is unchanged.

## Context

Every tool in this template and its sibling knowledge template prints text that owners, agents
and scripts act on: action lines, notices, lists, status blocks, check findings and diagnostics.
That text is an interface, not an implementation detail. The tools grew organically, however,
and no document owned it. Early tools established a `<tool>:` habit; later tools copied local
examples; the two templates drifted. An audit found the root command doubled in unknown
tool/command errors, a check with no final summary, a search miss reported as a failed probe,
contradictory streams for negative verdicts, Unicode arrows in event lines, Title Case labels
against lowercase blocks, and workspace version surfaces showing bare SemVer while the file and
`update status` showed the tag. Tests pinned incidental wording, so those differences survived
the gates.

The fix is not another list of exceptions. Output is the CLI interface: derive a small contract
from established command-line conventions and apply it to every line both templates print. The
normative syntax and examples live in the [tool output contract](../reference/output-contract.md);
this ADR records why that contract exists, the three invariants and the decisions behind it.

The conventions are taken from the [POSIX Utility Conventions](https://pubs.opengroup.org/onlinepubs/9699919799/basedefs/V1_chap12.html)
(primary output on stdout, diagnostics on stderr, exit status 0 for success and greater than 0
for failure), the GNU Coding Standards' [Program Behavior](https://www.gnu.org/prep/standards/html_node/Program-Behavior.html)
(error messages identify the program, go to stderr and exit nonzero), the
[Command Line Interface Guidelines](https://clig.dev/) (stdout is primary output, stderr is
messages/logs/errors; consistency; human-first but scriptable) and
[12 Factor CLI Apps](https://medium.com/@jdxcode/12-factor-cli-apps-dd3c227a0e46) (human-readable
default plus explicit machine formats).

## Decision

### 1. Three invariants and one event grammar

The contract has three invariants; the first is the stream/exit interface, the second is the
event grammar, and the third keeps structured formats out of that grammar.

**Invariant 1 — stream and exit code are the interface.**

| Outcome | stdout | stderr | exit |
|---|---|---|---:|
| command produced its result: action, no-op, notice, list/status, check report, help/version | result | empty | 0 |
| command produced a negative verdict: check problems, verify/build failure, invalid data reported as findings | findings + summary | raw per-item failure detail only where a batch command needs it | 1 |
| command could not produce a result: usage, configuration, environment/network, I/O, missing record, unexpected error | empty | one diagnostic | 2 |
| policy or state refusal | empty | one diagnostic | 3 |

stdout is the answer; stderr is why there is no answer. `check` findings are the answer to "what
is wrong with this tree", so they stay on stdout with exit 1. "Nothing matched" is a successful
empty result (exit 0), not a failed probe. `update notice` exits 2 when it cannot check;
`notice = false` is an intentional silent no-op. No ANSI, prompts, progress bars or stack
traces appear in normal output.

**Invariant 2 — every one-line event uses one grammar.**

```text
<scope>: <event> [(<qualifier>)] [; <next step>]
```

`scope` is the manifest tool name (`update:`, `library:`) or, for a command-level verdict or
diagnostic, `<tool> <command>:` (`library verify:`, `figures build:`); only the
kernel's error wrapper writes the root command, once. The event starts lowercase (a past-tense
verb or a state clause); the qualifier/reason is parenthesised, never a second prose colon; at
most one `; <next step>` follows, with commands in backticks; one line, no trailing period,
ASCII `->` for transitions. Runtime IDs and values stay verbatim. Failure hint reasons are short
categories (`network error`, `network timeout`, `source error`, `local version error`,
`configuration error`). Kernel diagnostics keep context chains (`root: tool command: reason`);
those are structured context, not event prose.

**Invariant 3 — structured formats are not event lines.**

- Check findings: `<repo-relative-path>: <CODE> <message>[: <detail>]`, one per line; rule codes
  and their meanings stay. Every `check` and `<tool> check` ends with `check: N problem(s)` or
  `<tool> check: N problem(s)[, M warning(s)][, N note(s)]`; caveats and notes precede the
  summary; exit 1 if there are problems and 0 otherwise.
- Label blocks: lowercase aligned keys (`id`, `created`, `local version`, `latest version`,
  `status`, `lease`), with values such as `lease: active (session-...)`; `update status` is the
  model.
- Lists and tables: one record per line, layout owned by the command; empty is a normal result,
  either empty output or a stable `<tool>: <state>` line such as `library: empty`, exit 0.
- Views and documents: `state read`, generated catalog and history Markdown, help, `--help`,
  `spec` JSON and search JSON keep their own schemas; their Markdown may use `—`, `·` and `→`.
- Machine seams: a command whose product is a new ID prints only the bare ID; JSON is stdout
  with no prose; human-readable output remains the default.
- Batch raw detail: `figures build` may print raw generator output after its per-item event line
  on stderr; its summary stays on stdout and the exit code is 1 on failure.

Ownership follows the same split: the kernel owns root help, tool and command help, `spec`,
`--version`, dispatch errors and the root prefix once. A tool owns its own area's action, info
and failure lines and never includes the root command. Check modules own findings and summaries;
views own their layout.

### 2. No legacy exception list

After the migration there is one contract for tool output in both templates, with no
grandfathered exception register. The structured formats above are first-class formats under
the contract, not deviations from it. Every current CLI event line, diagnostic, check finding
and summary, label block, list empty state, stream and exit code is migrated in the same
release, and the exact-output tests and owner documentation are updated with it. Where a
property can be checked mechanically (root prefix once, known removed forms, ASCII arrows in
event lines, version spelling), a static audit or test may guard it; such a test is
implementation detail, not a second contract.

### 3. Version display uses the release tag

User-facing version surfaces always use the release-tag spelling with `v`: `workspace v0.5.0`,
`knowledge v0.8.0`, `spec.version` `"v0.5.0"` / `"v0.8.0"`. `VERSION`, annotated tags and
`update status` keep the same `v` prefix. `lib.root_version(path)` is the one reader for the
root `VERSION`; there is no bare-SemVer display variant.

This amends the display choice in
[ADR 0042](0042-version-surfaces-read-the-root-version.md), which reported bare SemVer to
preserve the then-existing `workspace 0.1.1` spelling. The single-version-record rule, the
shared tag validation and the exit-2 behavior for a missing or malformed `VERSION` remain. The
sibling knowledge template already printed `knowledge v0.7.0` and `"v0.7.0"`; the contract
records the same rule for both templates. `--version` remains the fast, tool-free path.

### 4. Update notice reliability is part of the same release

The accepted reliability revision is included in the contract release and amends the notice
cache, retry, silent-failure and Start clauses of
[ADR 0046](0046-add-a-cached-update-notice.md):

- **Cache only successful observations.** `tmp/cache/update/notice.toml` uses schema 2 and
  records only `schema`, `source`, `created_at`, `from_version`, `to_version` and `releases`.
  The older `result` field and error-record variant are removed; a schema-1 cache is treated as
  unusable and refreshed. A failed check writes nothing and leaves an existing cache untouched,
  so the next invocation retries immediately. There is no negative cache and no
  `notice_retry_minutes` setting.
- **A known update stays visible.** When the cache has `local == from_version` and
  `from_version < to_version`, the update line prints from cache regardless of age, source
  availability or network. `notice_ttl_hours` is the refresh interval for up-to-date or ahead
  observations, not a suppressor of a known update.
- **A failed check is visible.** When `update notice` cannot produce its result, it prints the
  failure hint on stderr and exits 2; the exact line is
  ``update: check failed (<category>); will retry on next invocation; run `python tools/tools.py update status` for details``.
  `notice = false` remains an intentional silent no-op with exit 0; a successful check with no
  update is silent exit 0; a known update is stdout exit 0. `update status` remains the live
  diagnostic with raw detail (stderr, exit 2).
- **The Start instruction handles both streams.** `AGENTS.md` tells the agent to read stdout for
  a known update and ask the owner before inspecting or applying it. On the stderr
  `update: check failed` line the agent tells the owner that the check failed, does not report
  the checkout as up to date, and continues the task. It does not run `update status`
  automatically; the owner can ask for it.
- **Timing stays explicit.** `[tools.update]` keeps `notice`, `notice_ttl_hours` (24),
  `notice_timeout_seconds` (10) and `git_timeout_seconds` (120). An old config that still has
  `notice_retry_minutes` keeps working; the field is ignored. `check` stays offline and validates
  the remaining fields.

The rules above are the reliability half of the same tag: workspace v0.5.0 and knowledge
v0.8.0. No multi-channel fallback, in-call retry, `update plan`, auto-download/apply or
harness plugin is added.

### 5. Scope, migration and enforcement

In scope: every CLI event line (action, no-op, notice, failure, refusal), every diagnostic and
root-prefix fix, check findings and summaries, label blocks and list/table empty states, stream
and exit-code placement, and the docs, AGENTS, owner READMEs, examples and exact-output tests
that describe or pin them.

Out of scope: record formats, generated catalog/journal/state bytes, JSON keys and schemas
(`spec`, `library search --json`), check rule codes and finding semantics, ID/path/time formats,
data ownership, write locations, and command paths or flags except where a reliability or
stream decision above changes them. No product feature is added beyond the accepted notice
reliability revision.

The migration is one release in both templates: workspace v0.5.0 and knowledge v0.8.0. Output
changes are breaking for callers and scripts, so they are called out in the release notes and
the compatibility guidance; no compatibility mode or legacy output flag is added. Existing
specializations take the template-owned files and merge the changed `[tools.update]` settings;
no record, schema or data migration is needed. Every new or changed output line updates its
exact-output test and owner README/example in the same change.

## Rationale

- Output is the part of the tool a caller consumes. Once stdout, stderr, exit status and line
  shape are relied on by an owner, an agent or a script, changing them is an interface change.
  Treating them as an afterthought is what produced contradictory streams and two version
  spellings in the first place.
- Unix and modern CLI conventions already answer the hardest cases: primary output on stdout,
  diagnostics on stderr, nonzero exits for failure. The three invariants are a small local
  reading of those conventions that fits a checkout-run template; the detailed syntax lives on
  one normative page instead of being repeated or contradicted in several READMEs.
- Structured formats are answers too. Forcing check findings (`path: CODE message: detail`),
  JSON, help and generated views through the event grammar would destroy useful structure;
  making them first-class formats keeps the grammar one line and the machine seams stable.
- One migration with no legacy register is simpler than a shrinking exception list. An
  exception list becomes a second style guide and invites new code to copy the old forms; a
  complete migration gives every tool the same model and lets exact tests enforce it. The cost
  is a breaking release, called out as such.
- The `v` prefix is the spelling already present in `VERSION`, tags, `update status` and the
  entire knowledge template. Choosing it for `--version` and `spec.version` removes the only
  bare-SemVer display variant and gives agents and scripts one spelling to compare. A numeric
  format for programmatic callers remains available by stripping a known prefix, or later by a
  dedicated structured field rather than a second display variant.
- Negative caching turned one network failure into an hour of silence. Caching only successful
  observations, keeping a known update visible, and reporting a failed check on stderr with
  exit 2 make the notice simple and honest: a check that did not happen is not an "up to date"
  result. The agent can tell the owner about a failure without running another network call.
- Combining the reliability revision and the contract migration in one tag avoids two
  consecutive output-breaking releases and leaves one coherent release to document, test and
  sync.

## Consequences

- CLI output is a breaking interface in v0.5.0 and v0.8.0. Scripts and tests that matched old
  strings, read warnings from stdout, relied on exit 1 for "nothing matched", or parsed a
  bare-SemVer `spec.version` must be updated. No compatibility flag is provided.
- Every tool and check is migrated in the same release: event lines follow one grammar, check
  summaries exist consistently, invalid data is reported as findings on stdout with exit 1,
  `memory search` returns success for no match, `update download` emits a prefixed block, and
  root prefixes appear once. Check rule codes, JSON schemas, generated views and record formats
  keep their meaning.
- `--version`, `version` and `spec.version` now read `lib.root_version(<root>/VERSION)` and
  report the `v` tag; `VERSION`, tags and `update status` are unchanged. Callers that need the
  numeric SemVer can strip the marker.
- `update notice` writes a success-only schema-2 cache. Old schema-1 caches and any
  `notice_retry_minutes` setting in a local config are ignored; the disposable cache refreshes
  on the next successful check. A failed check now writes one stderr line and exits 2 instead
  of printing nothing; `AGENTS.md` Start tells the agent to report the failure, not to claim the
  checkout is up to date, and not to run `update status` unless the owner asks. `notice = false`
  stays silent.
- The exact-output suite grows and owner README examples change, and the docs router gains the
  output-contract reference. `check` gains no network dependency and
  remains offline; the contract page and ADR are template-owned docs.
- No new tool, area, protocol, state, record field, config key or command is added by the
  contract itself; the only config change is the removal of `notice_retry_minutes`.

## Revisit when

- a new output class does not fit the three invariants (for example streaming, a progress
  protocol, binary output or interactive prompts);
- color, localization or a machine-readable default format is requested; that needs a designed
  opt-in, not an exception to the stream rule;
- a second caller needs a structured version object or numeric SemVer rather than the display
  string; add a structured field instead of restoring a display variant;
- output is consumed by a shared server or untrusted workspace, where the current
  trusted-checkout assumptions no longer hold;
- a harness adapter can inject notices at session start, or real sessions justify an in-call
  retry, a second discovery channel, or a read-only `update plan`;
- the static output guards become brittle enough that they test prose rather than contract
  properties; narrow them to the interface properties or remove them in favour of exact-output
  tests.
