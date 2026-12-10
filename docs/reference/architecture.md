# Architecture

The workspace is a root command over a small set of tools and areas. Only areas that have
been designed appear here; there are no placeholder areas. `workspace spec` is the
machine-readable source for commands and adapters.

## Root

```text
agent-workspace/
├── config.toml              host, root command, ids, tool enablement/settings
├── docs/                    philosophy, reference, how-to, decisions
├── .agents/                 the agent's own areas
│   └── state/               records of what is true now
├── tools/                   programs, source only
│   ├── tools.py             kernel: discovery, validation, dispatch
│   ├── lib.py               shared record, ID and view helpers
│   ├── host/                base tool: fs, clock, env, session (+ lock extension)
│   ├── check/               aggregate check + docs/cache/STM contract
│   ├── state/               state tool
│   ├── tmp/                 scratch and cache tool
│   ├── identity/            optional identity tool
│   └── memory/              optional memory tool
└── tmp/                     runtime scratch, gitignored, never backed up
```

Optional areas (`.agents/identity/` and `.agents/memory/`) are created only when
their tool is enabled; the public template does not seed them.

## The kernel

`tools/tools.py` discovers every `tools/<name>/tool.toml`, validates the manifest, imports
the entry module, builds the command tree and dispatches. `tools/lib.py` holds shared frontmatter, ID and view helpers; the host supplies session,
time and atomic-write primitives. A tool declares `optional = true` when it
is optional; the kernel skips it unless `config.toml [tools.<name>].enabled` is true.

`tools/host/` is the base every other tool is built on. It owns the filesystem, clock,
environment and session ports and imports the standard library only. `lib` depends on the
host; no host code knows a record, an identity or another tool.

Every tool check is aggregated by `tools/check/`; the same tool also checks the docs layout
and rejects bytecode or caches outside `tmp/`.

## state — records of what is true now

```text
.agents/state/
├── README.md                area policy
├── entries/                 flat records; frontmatter names the protocol
│   ├── TSK…md               task
│   ├── HND…md               handoff
│   └── SUC…md               succession
├── sessions.md              append-only session ledger
├── current.md               generated view: unfinished records
└── history.md               generated view: terminal records in the recent window
```

- Protocols are adapters under `tools/state/protocols/<protocol>/`; adding a protocol does not
  change the engine.
- Every protocol has a manifest, a module and a `stm.md` state-transition matrix; the
  matrix standard is [stm.md](stm.md).
- `current.md` / `history.md` are generated and compared by `workspace state check`; `history`
  shows terminal records resolved in `[tools.state].history_days`, while `state read history
  --all` prints every terminal record.
- IDs are `TSK…`, `HND…` and `SUC…`; the file is an ID, the frontmatter names the protocol.
- `succession` is registered only when `[tools.identity].enabled` is true.

## identity — optional persistent session identity

```text
.agents/identity/
├── entries/                 PER…md persona cards
├── leases/                  LSE…md lease entries
├── current.md               generated view: active leases
└── history.md               generated view: recent lease transfers
```

- Enabled only by `[tools.identity].enabled`; disabled the tool and the state
  succession protocol are absent. Its area is created when the tool is enabled.
- `persona` is the only card kind; its section format is declared in
  `kinds/persona/kind.toml`, and lease fields in `lease.toml`. There are no role
  templates.
- A lease entry is one append-only transfer with `at`, `identity`, `from`, `to`,
  `succession` and `reason`; the generated views are compared by `identity check`.
- The identity tool records succession IDs but does not import state; the fixed order is
  state succession accept, then identity assume.
- Every tool declares its STM in `tool.toml`: `stm.md`, `protocols`, or `none`.

## memory — optional semantic memory

```text
.agents/memory/
├── entries/                 flat memory entries; moment-name files
├── index.md                 generated view: active entries
├── retired.md               generated view: retired entries
└── uses.md                  append-only citations
```

- Enabled only by `[tools.memory].enabled`; disabled the tool is not discovered.
- Kinds (`warning`, `concept`, `precedent`, `preference`) and sources
  (`user`, `agent`, `repo`, `doc`, `web`) are adapters under `tools/memory/`.
- `index.md` and `retired.md` share the same grammar; the Legend is generated from the
  installed kinds.
- `uses.md` is a citation ledger, not a read/consult log.

## tmp — disposable scratch and caches

```text
tmp/
├── index.md                 generated view: scratch entries, newest first
├── scratch/                 kind: scratch
│   └── SCR…/
│       └── NOTE.md          What / Why / Discard when
└── cache/                   kind: cache
    └── <tool>/              one tool's regenerable cache
```

- `tmp/` is gitignored and disposable; it is not a record system and has no status.
- Scratch items have `SCR` IDs, a NOTE and an INDEX row; cache entries have only a tool name.
- Kinds are adapters under `tools/tmp/kinds/`; the engine, read/list/index/check and the
  common commands are fixed.
- Tool caches belong under `tmp/cache/<tool>/`; Python bytecode is never written.

## File classes

| Class | Examples | Tracked | Mutability |
|---|---|---|---|
| authored policy | `README.md`, ADRs, docs | yes | reviewed |
| authored record | state entries, identity cards, lease entries, memory entries, NOTE, ledgers | yes | append or in-place with history |
| generated view | `current.md`, `history.md`, `index.md`, `retired.md` | yes | regenerated by the tool |
| runtime scratch | `tmp/entries`, `tmp/cache`, `tmp/index.md` | no | disposable |
| cache | `tmp/cache/<tool>/` | no | delete freely |

`workspace check` is the green gate; `workspace spec` is the interface listing. A page links
to those instead of copying their exhaustive output.
