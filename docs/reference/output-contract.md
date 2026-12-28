# Tool output contract

This is the normative contract for every CLI line a tool prints. It applies to stdout and
stderr in both the workspace and the sibling knowledge template. It is an interface, not a
style suggestion: the kernel, tools, checks, tests and owner documentation share it.
The rationale is [ADR 0047](../decisions/0047-adopt-a-tool-output-contract.md); the phase views
follow the [start and finish lifecycle](lifecycle.md) and
[ADR 0050](../decisions/0050-two-phase-lifecycle.md).

## 1. Streams and exit codes

| Outcome | stdout | stderr | exit |
|---|---|---|---:|
| The command produced its result: action, no-op, notice, list/status, check report, help/version | result | empty | 0 |
| The command produced a negative verdict: check problems, verify/build failure, invalid data reported as findings | findings + summary | raw per-item failure detail only where a batch command needs it | 1 |
| The command could not produce a result: usage, config, environment/network, I/O, missing record, unexpected error | empty | one diagnostic | 2 |
| Policy/state refusal | empty | one diagnostic | 3 |

- **stdout is the answer; stderr is why there is no answer.** Never print an error on stdout.
- `check` findings are the answer to "what is wrong with this tree": stdout, exit 1.
- "Nothing matched" is a successful empty result (exit 0), not a failed probe.
- `update notice` is an advisory check; a failed network attempt is retried silently within
  `max_retries` and the shared `total_timeout_seconds` deadline, and if it still cannot check it
  prints one stderr line and exits 2. `notice = false` is an intentional no-op: silent, exit 0.
- No ANSI, prompts, progress bars or stack traces in normal output.

## 2. Event lines

Every one-line event message (success, no-op, notice, failure, refusal) uses:

```text
<scope>: <event> [(<qualifier>)] [; <next step>]
```

- **scope** is the manifest tool name (`update:`, `library:`); for a command-level verdict or
  diagnostic it may be `<tool> <command>:` (`library verify:`, `figures build:`, `update
  notice:`). The kernel writes the root command (`workspace:`, `knowledge:`) only once in its
  own error wrapper. A tool must never include the root prefix itself.
- **event** starts lowercase: a past-tense verb (`verified`, `downloaded`, `check failed`) or
  a state clause (`local version v0.10.0 is up to date`). Runtime IDs/values stay verbatim.
- **qualifier** (reason, state, count) is parenthesised: `check failed (network error)`,
  `(prerelease)`, `N problem(s)`. Do not chain a second prose colon.
- **next step**: at most one `; <do this>` clause. Commands in backticks.
- One line; no trailing period; ASCII `->` for transitions; no Unicode arrows in event lines.
- Success/action lines are usually `stdout`, exit 0; warnings/failures follow section 1.

Examples:

```text
memory: verified entry-name
update: local version v0.9.0 -> v0.10.0; run `python tools/tools.py update status`
update: check failed (network error); will retry on next invocation; run `python tools/tools.py update status` for details
update: local version v0.10.0 is up to date; nothing to download
```

Failure hint reasons are short categories: `network error`, `network timeout`, `source
error`, `local version error`, `configuration error`. A deadline stop is
`network operation timed out after <N>s` on `update status`/`update download` and maps to
`network timeout` for the notice hint; retries add no stdout or stderr line. Raw git/network
details belong to `update status` (stderr, exit 2).

## 3. Structured formats (not event lines)

- **Check findings**: one line per problem, `<repo-relative-path>: <CODE> <message>[: <detail>]`.
  Path, rule code and detail colons are structured syntax and stay; rule codes keep their
  meaning. `check` and every `<tool> check` end with `check: N problem(s)` or `<tool> check:
  N problem(s)[, M warning(s)][, N note(s)]`; exit 1 if problems, 0 otherwise. Caveat/note
  lines appear before the summary.
- **Label blocks**: lowercase aligned keys (`id`, `created`, `local version`, `latest
  version`, `status`, `lease`, ...), no Title Case labels and no extra colon inside a value:
  `lease: active (session-...)`. `update status` is the model.
- **Lists/tables**: one record per line; header/row layout owned by the command. Empty is a
  normal result: either empty output or a stable `<tool>: <state>` line such as `library:
  empty`, exit 0.
- **Views/documents**: `state read`, `startup`, `finish`, generated catalog/history Markdown,
  help, `--help`, `spec` JSON and `search --json` keep their own schemas. Generated Markdown
  views follow the [view format](view-format.md): record inventory/index views are tables,
  narrative catalog lists and checklists stay lists, and stable ledgers keep their existing
  headers. Their Markdown may use `—`, `·` and `→`.
- **Phase views**: `python tools/tools.py startup` and `python tools/tools.py finish` are
  read-only root views, not tool commands and not event lines. Each takes no arguments, runs no
  tool command or handler, and prints its steps in ascending numeric order (`startup_order` /
  `finish_order`) with the command, its step summary (manifest command summary or kernel-table
  summary) and its owner pointer (`tools/<name>/README.md#start` or `#finish`; kernel `spec`
  points to `tools/README.md#start`). They are distinct views; finish is strictly read-only and
  there are no kernel-owned finish steps.

  The exact default workspace `startup` output is:

  ```text
  startup — run these steps in ascending order

    10  python tools/tools.py state read
        Print a generated view.
        owner: tools/state/README.md#start

    20  python tools/tools.py handbook routes
        Print active routes, page paths and their triggers.
        owner: tools/handbook/README.md#start

    30  python tools/tools.py check
        Run every check.
        owner: tools/check/README.md#start

    40  python tools/tools.py spec
        Show enabled commands for this instance.
        owner: tools/README.md#start

    50  python tools/tools.py update notice
        Print a cached notice when a newer template release is available.
        owner: tools/update/README.md#start
  ```

  The exact default workspace `finish` output is:

  ```text
  finish — run these steps in ascending order

    10  python tools/tools.py check
        Run every check.
        owner: tools/check/README.md#finish
  ```

  When both optional workspace tools are enabled, `startup` adds `identity read` at 15 and
  `memory list` at 25 in the same format, and `finish` output is:

  ```text
  finish — run these steps in ascending order

    10  python tools/tools.py check
        Run every check.
        owner: tools/check/README.md#finish

    20  python tools/tools.py memory check
        Validate entries, citations, recalls and views; report pending recalls for this session.
        owner: tools/memory/README.md#finish

    30  python tools/tools.py identity check
        Validate cards, lease entries and generated views.
        owner: tools/identity/README.md#finish
  ```

  The exact knowledge `startup` output is:

  ```text
  startup — run these steps in ascending order

    30  python tools/tools.py check
        Run every check.
        owner: tools/check/README.md#start

    40  python tools/tools.py spec
        Show enabled commands for this instance.
        owner: tools/README.md#start

    50  python tools/tools.py update notice
        Print a cached notice when a newer template release is available.
        owner: tools/update/README.md#start
  ```

  The exact knowledge `finish` output is:

  ```text
  finish — run these steps in ascending order

    10  python tools/tools.py check
        Run every check.
        owner: tools/check/README.md#finish
  ```

  `spec` is unchanged: it remains the capability inventory and adds no `startup`/`finish` array
  and no `startup_order`/`finish_order` field. Root `--help` still lists tools only. Adding the
  views changes no event line. See the [start and finish lifecycle](lifecycle.md) for the
  complete phase tables and admission rules.
- **Machine seams**: a command whose product is a new ID (`new`) prints only that bare ID;
  JSON output is stdout with no prose; human-readable lines remain the default.
- **Batch raw detail**: `figures build` may print raw generator output after its per-item event
  line on stderr; the summary stays stdout and exit is 1 on failure.

## 4. Errors

Kernel errors are `{root}: {detail}` on stderr. The detail may be a context chain
(`update status: takes no arguments`, `task claim: ...`, `config [tools.update].source is
required`) because that is structured diagnostic context; it must not repeat the root prefix
and should be one line without a trailing period. Runtime values quoted in errors use `'...'`.

## 5. Version display

User-facing version surfaces always use the release-tag spelling with `v`: `workspace
v0.10.0`, `knowledge v0.13.0`, `spec.version` `"v0.10.0"`/`"v0.13.0"`. `VERSION`, annotated tags
and `update status` keep the same `v` prefix. `lib.root_version(path)` is the one reader;
there is no bare-SemVer display variant.

## 6. New output checklist

1. Decide the class: result, negative verdict, unable-to-run, refusal, finding, or view.
2. Put it on the right stream and return the right exit code.
3. For an event line, use one scope colon, lowercase event, parenthesised qualifier and at
   most one next step.
4. Keep structured formats structured; do not invent a new prefix (`search:`, `created:`).
5. Update the exact-output test and the owner README/example in the same change.
