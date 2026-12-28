# tmp — tool, disposable scratch and tool-owned caches

The tmp tool owns the workspace's regenerable work area: scratch entries, tool-owned caches and
transient tool probes. It is not a record system: entries exist to be used and discarded, not to
be tracked. The area is gitignored and never backed up. It owns only workspace-owned temporary
material; harness-owned runtime temp lives outside the workspace (see [Not this tool's temp](#not-this-tools-temp)
and [ADR 0044](../../docs/decisions/0044-harness-runtime-temp-stays-outside-the-workspace.md)).

## Shape

```text
tmp/
├── index.md              generated: ID | Kind | Created | Title
├── scratch/              kind: scratch (disposable work areas)
│   └── SCR…/NOTE.md
└── cache/                kind: cache (tool-owned caches, probes and logs)
    └── <tool>/           tool or owner key; e.g. host, pytest, coverage
```

- The root holds `index.md` and the directories declared by installed kinds.
- `index.md` is a generated table, `| ID | Kind | Created | Title |`, newest first: ID in
  backticks, kind plain, `Created` the full timestamp rendered from the ID, title escaped by the
  shared plain-text `lib.table_row`/`lib.table_cell` helper (whitespace collapsed, raw
  backslashes then pipes escaped, no truncation). With no indexed entries its body is
  `- none yet`, never a header-only table. See [view-format](../../docs/reference/view-format.md).
- A kind's entries are flat inside its directory; no date or subtype nesting.
- `tmp/` missing is valid: the tool has nothing to do.
- `cache/<tool>/` is the deterministic home for one tool's regenerable output: caches, probes,
  logs and temporary data. The key is the tool or owner name; any valid key is discovered
  without registration. A tool removes transient output in `finally`; an empty directory is
  acceptable, a leftover probe is a problem.
- `kernel` is the owner key for shared kernel runtime output, including the session-registry
  lock at `tmp/cache/kernel/sessions.lock`; `tmp cache clean kernel` removes it.

## Kinds are adapters

The engine is fixed; kinds are discovered from `kinds/<kind>/kind.toml` and loaded from
`kinds/<kind>/<kind>.py`.

A kind declares:

- `kind`, `command`, `directory`, `order`, `summary`;
- `identity` — `id` (time-sortable ID) or `key` (directory name);
- `id_prefix` — required for `id`, registered under `config.toml [ids.prefixes.tmp]`;
- `note` — whether each entry has `NOTE.md`;
- `index` — whether entries appear in `tmp/index.md` (requires `id` and `note`);
- `clean` — `entry`, `key`, `key-or-all`, or `all`;
- `commands` — verbs exposed as `python tools/tools.py tmp <command> <verb>`.

Adding a kind is a new directory plus manifest (and module); the engine does not change.
`scratch` and `cache` are the first two kinds.

## Commands

```text
python tools/tools.py tmp list
python tools/tools.py tmp index
python tools/tools.py tmp check

python tools/tools.py tmp scratch new --title ... --what ... --why ... --discard-when ...
python tools/tools.py tmp scratch discard <ID>

python tools/tools.py tmp cache clean <tool>
python tools/tools.py tmp cache clean --all
```

- `list` is the single read surface; there is no per-kind list command.
- `index` regenerates `tmp/index.md`; mutating kind commands do it automatically.
- `check` validates layout, kind entries and the generated index.
- `scratch` entries are disposable; `discard` names exactly one ID. A scratch note that says
  "promoted" means the durable part was deliberately authored in its owner area (for example a
  handbook page), not that the scratch directory becomes a record.
- `cache` is keyed by tool or owner name; delete one tool or all with `--all`.
- No `--dry-run`: the exact target is the confirmation; `tmp list` is the preview.

## Not this tool's temp

- **System temp for an agent probe** is the narrow exception: transient material that must not
  enter the workspace may use the system temporary directory. The agent removes its own probe;
  nothing in `tmp/` or a durable record depends on it. It is not a cache entry and does not appear
  in `tmp list`.
- **Harness-owned runtime temp** — for example DSH change snapshots, spill files, sandbox private
  temp, screenshot helpers and locks — belongs to the harness, lives outside the workspace and is
  not workspace scratch. Do not redirect it into `tmp/`, copy it into an area, cite it as durable
  evidence, or clean it with `tmp` commands. See
  [ADR 0044](../../docs/decisions/0044-harness-runtime-temp-stays-outside-the-workspace.md).
- **Durable local facts, policies and owner files** belong to `.agents/handbook/`, never to
  `tmp/`. `tmp` is disposable; a handbook page survives `tmp` cleanup and is read through its
  routes. See [tools/handbook/README.md](../handbook/README.md).
- `tmp check`, `tmp cache clean` and `check` operate only inside this checkout. They cannot see
  and must not touch the OS temp directory or a harness cache.

## Caches and bytecode

All tool-owned caches and transient probes live under `tmp/cache/<tool>/`. Python bytecode is not
written at all: every tool sets `sys.dont_write_bytecode`, and the kernel entry does the same
before importing. A `__pycache__` under `tools/` is a check failure, not an ignore rule.

A tool that keeps a cache does so only when it pays off; a tool that needs ephemeral output, such
as the host probe, uses `tmp/cache/<tool>/` and removes transient content in `finally`. The tmp
directory is the only regenerable root; there is no top-level `.cache`.

## Lifecycle

`tmp` declares no `startup_order` or `finish_order` and owns no phase step. `tmp list` is a read
convenience; `index`, scratch and cache commands mutate or delete disposable data and are task
or administrative actions, not unconditional Startup or Finish obligations. See the
[Start and finish lifecycle](../../docs/reference/lifecycle.md).
