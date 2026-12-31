# agent-workspace

A checkout-run workspace for you and your AI assistant: durable records of current work,
tool-owned areas, disposable scratch, and the checks that keep the tree honest. It is
a workbench and a record of experience, not a Python package or a service.

**In the family:** [agent-baseline](https://github.com/FrozenYty/agent-baseline) is the
user-global instruction baseline; **agent-workspace** is the workbench;
[agent-knowledge](https://github.com/FrozenYty/agent-knowledge) is the knowledge library.

> **Using an AI assistant?** Copy the [prompt below](#start-with-your-ai-assistant) into it; the
> assistant reads `AGENTS.md` and follows `docs/how-to/start.md`. Optional tools are off by
> default and only your explicit choice enables them. See the
> [optional-tool policy](docs/reference/optional-tools.md). For a page by question, use the
> [docs router](docs/README.md).

## What this is

This is one workspace instance: a git checkout with a `config.toml`, tool-owned areas under
`.agents/` and `tmp/`, and a behavior test suite for the reference template. The files are the
record; there is no server, package install, or launcher.

**Specializing** means choosing this checkout's host facts and optional tools in `config.toml`,
then running the owning commands and checks. It is not a package installation and it does not
copy another workspace's records. A human can follow [specialize.md](docs/how-to/specialize.md);
an AI assistant uses [start.md](docs/how-to/start.md).

The tools and areas are mapped in [roles.md](docs/reference/roles.md); the system map is in
[architecture.md](docs/reference/architecture.md). Each tool's own README owns its contract,
commands, and enablement steps. Every CLI line follows the [tool output
contract](docs/reference/output-contract.md): stdout is the result, stderr is the reason there
is no result, and exit codes 0/1/2/3 distinguish a result, a negative verdict, inability to run
and a refusal. Generated Markdown views follow the [view format](docs/reference/view-format.md):
record inventory and index views are Markdown tables, memory recall checklists keep their list
form, and stable ledgers keep their existing headers.

## Choose your path

| If you are… | Start here |
|---|---|
| A new owner with an AI assistant | Copy the [prompt below](#start-with-your-ai-assistant) into your assistant. It reads `AGENTS.md`, checks the checkout, explains the tools and offers optional tools one at a time. |
| An owner who wants to inspect or configure manually | Follow [specialize this checkout](docs/how-to/specialize.md), then close with the generated `finish` view (`python tools/tools.py finish`; its order-10 `check` is the gate). |
| Returning to a specialized checkout to look for a newer template | A session opens with the generated `startup` checklist, whose `update notice` step is the cached reminder; it closes with the generated `finish` view. Run `python tools/tools.py update status` for the live answer, then follow [apply a template update](docs/how-to/apply-template-update.md) if an update exists. |
| Looking up a word, a rule or an owner | Start at the [docs router](docs/README.md) or [workspace concepts](docs/reference/concepts.md); [roles.md](docs/reference/roles.md) maps tools and owners. |
| Maintaining the template itself | Use the [docs router](docs/README.md), [architecture](docs/reference/architecture.md), [update release contract](tools/update/README.md) and [decisions](docs/decisions/). |

## Tools

The tools follow one canonical order derived from their manifests: foundation tools first,
other required tools by name, then optional tools by name. The same order is used by `spec`,
`--help`, this table, and the other `## Tools` maps; a new required or optional tool inserts by
name. The table is the map; each owner README is the manual.

Start and finish are two symmetric, distinct phases. Startup is the unconditional pre-work
context and baseline; Finish is the unconditional pre-report closure and is strictly read-only.
Each has explicit per-phase command metadata (`startup_order` / `finish_order` in `tool.toml`)
and a generated, read-only root view: `python tools/tools.py startup` and
`python tools/tools.py finish` print the ascending checklists and each step's owner README.
Canonical tool order does not imply or change them. Default template startup is 10 `state read`,
20 `handbook routes`, 30 `check`, 40 `spec`, 50 `update notice`; default finish is 10 `check`.
Enabled optional tools add their own read-only phase rows according to their manifests and owner
enablement contracts; see the [start and finish lifecycle](docs/reference/lifecycle.md) and
[ADR 0050](docs/decisions/0050-two-phase-lifecycle.md), which amends
[ADR 0049](docs/decisions/0049-explicit-startup-order.md).

| Tool | Required? | Area | What it is for |
|---|---|---|---|
| host | required (foundation) | — | filesystem, clock, session and advisory-lock ports |
| check | required (foundation) | — | aggregate gate over tools, docs, caches, links, protocols, skills and the session registry |
| handbook | required | `.agents/handbook/` | local facts, policies and files, self-registered by key; routes are read at start via `handbook routes`; empty is valid |
| state | required | `.agents/state/` | current work truth: tasks, handoffs and generated views; reads the session registry for references |
| tmp | required | `tmp/` | managed scratch entries and tool-owned caches/probes |
| update | required | — | template release status, success-only cached notice with bounded retries, and snapshot downloads under `tmp/cache/update`; never merges |
| identity | optional | `.agents/identity/` | pure role charters and one append-only tenure `Events` log per role; the holder routes via `identity brief`; anonymous until bound |
| memory | optional | `.agents/memory/` | evidence-backed reusable claims with review, citations and recall checklists |

The `Area` column identifies the tools that own an area; tools without one are infrastructure.
Optional tools are off by default. Whether to enable one is entirely the owner's choice; the
assistant offers each one and never infers, preselects, or decides. The policy, discovery rules,
and enablement contract are in [optional-tools.md](docs/reference/optional-tools.md). Handbook is
not one of those choices: it is always available, starts empty, and its pages remain owner-authored.

## Start with your AI assistant

Copy this to your assistant; it does not need you to read the docs first:

```text
Read AGENTS.md and docs/how-to/start.md, then guide me through specializing this workspace in my language.
Explain the tools in canonical order. Offer every optional tool one at a time, off by default, and let me choose; I can say all off, enable all, finish, or stop.
Enable only what I explicitly choose; treat no, later, default, and "you decide" as off for undecided tools; never infer consent from my task, silence, or earlier setup.
If I ask for advice, explain effects and tradeoffs; do not treat it as a choice.
Apply only after the offer pass ends; do not re-offer a declined tool or write a setup ledger.
Do not create any user record as part of setup.
Run the checks and tell me what is true now. Do not ask me to read the docs first.
```

The assistant checks the checkout, explains the tools and each optional tool's effects, asks for
your choices one at a time, and applies only what you explicitly choose. It does not enable an
optional tool from a task description, create sample records or personas, install operating
system or harness software, add a git remote, write secrets, or commit/push without your request.
You can skip optional tools or say "default" and enable them later. The required handbook starts
with no area or pages; setup never authors a page for you. Add local facts and policies when you
have them, and readers consult its routes before acting.

## Run it manually

Requires Python 3.11 or newer (`tomllib` is used directly), a shell in the checkout root, and
`git` on `PATH` for the `update` commands (the workspace is normally a Git checkout for its
history). There is no installed command or launcher; use the entry directly:

```text
python tools/tools.py host check
python tools/tools.py startup
python tools/tools.py finish
python tools/tools.py spec
python tools/tools.py state read
python tools/tools.py check
python tools/tools.py update status
python tools/tools.py update notice
```

`host check` shows the workspace ports and whether the session variable resolves; read its
`session.id` row, not just the exit code. `startup` prints the ordered pre-work checklist — each
step's numeric order, command, summary and owner pointer — and `finish` prints the ordered
read-only closure checklist in the same format; neither runs a tool command or handler. Read
each step's owner README `## Start` / `## Finish`, carry out the steps in ascending order, and
use the [start and finish lifecycle](docs/reference/lifecycle.md) as the phase map. `spec` lists
the tools and commands enabled in this instance; it remains the capability inventory and carries
no `startup`/`finish` array or order fields. `check` is the structural gate and is included in
both views. `python tools/tools.py --version` prints the release tag, for example
`workspace v0.12.0`, and `spec.version` uses the same `v`-prefixed spelling. For the manual setup
steps (host facts, optional tools, verification), follow
[specialize.md](docs/how-to/specialize.md). The examples use `python tools/tools.py`;
`workspace` is an internal identifier generated views print, not a command to run. Python
bytecode is never written by the tools; workspace runtime scratch lives in `tmp/`, and
tool-owned caches and probes live under `tmp/cache/<tool>/`. Harness-owned runtime temp stays
outside the workspace. The repository root is authored-only: nothing generated belongs there.

`update status` is an explicit, read-only network query about template releases; it is not part
of `check`. `update notice` is the cached reminder run as startup step 50: it writes only
`tmp/cache/update/notice.toml` and caches successful observations. A known update prints on
stdout (`update: local version ... -> ...`); an up-to-date or disabled notice is silent exit 0.
A check that cannot complete prints one `update: check failed (...)` line on stderr and exits 2
without writing or overwriting the cache; tell the owner and do not treat the checkout as up to
date. The notice never changes `VERSION` or applies anything. The
[update owner README](tools/update/README.md#start) owns the response rules. `update download`
writes only `tmp/cache/update/`; the template source is `[tools.update].source` in `config.toml`
(the public
template by default, change it for a fork). Notice TTL, per-attempt timeouts, retry count and the
total network deadline are explicit `[tools.update]` settings: each network operation gets
`max_retries` extra attempts (default 1; 0 disables them) after a silent 1 s pause, and one
`total_timeout_seconds` ceiling (default 360) covers all network work in a single `notice`,
`status` or `download` invocation. Failed network git attempts, including timeouts, are retried
silently within `max_retries` and the shared `total_timeout_seconds` deadline; configuration,
local-version, missing-`git`, missing annotated release tag and clone-validation errors are
immediate on the first invocation. A failed network check reports its failure line only after
those retryable attempts or the shared deadline are exhausted. See
[ADR 0048](docs/decisions/0048-bound-update-retries-with-an-invocation-deadline.md). An Agent
merges updates; see [apply a template update](docs/how-to/apply-template-update.md).

With an AI assistant, the update prompt is: "Check for a template update and apply it if
appropriate; follow `docs/how-to/apply-template-update.md`."

## What this is not

- Not a Python package, console script, service, or plugin loader; there is nothing to install.
- Not a multi-user server, a backup product, or an auto-sync/auto-update system. Template updates
  are only reminded about (`update notice`); checking, downloading and merging remain explicit
  (`update status` / `update download`) and Agent-owned.
- Not a hidden policy engine: optional tools stay off until the owner chooses them; setup creates
  no sample records or personas to demonstrate itself.
- Not a substitute for your harness's permissions or the owner's judgment about their own work.

## Read next

- [Docs router](docs/README.md) — find the page for the question you have.
- [Workspace concepts](docs/reference/concepts.md) — one-line map of the workspace vocabulary.
- [Start and finish lifecycle](docs/reference/lifecycle.md) — admission rules, current phase
  tables and the generated `startup`/`finish` views.
- [Two-phase lifecycle](docs/decisions/0050-two-phase-lifecycle.md) — why Start and Finish are
  symmetric, read-only closure and generated views; amends
  [ADR 0049](docs/decisions/0049-explicit-startup-order.md), which introduced explicit startup
  order.
- [Tool output contract](docs/reference/output-contract.md) — streams, exit codes, event grammar,
  structured formats and version display.
- [Generated view formats](docs/reference/view-format.md) — which generated views are tables,
  their exact columns, cell and empty rules, and the ledger and checklist exceptions;
  rationale in [ADR 0051](docs/decisions/0051-generated-record-views-are-tables.md).
- [Tools, areas and roles](docs/reference/roles.md) — the ownership map and boundaries.
- [Optional-tool policy](docs/reference/optional-tools.md) — owner choice, offer rules, and the
  `## Enablement` contract.
- [Start with your AI assistant](docs/how-to/start.md) — the guided setup procedure.
- [Specialize this checkout](docs/how-to/specialize.md) — the manual procedure.
- [System map](docs/reference/architecture.md) — layers, tools, and cross-cutting contracts.
- [Host facts](docs/reference/host-facts.md) — what a specialization fills in.
- [Workspace contract](AGENTS.md) — the session-facing rules.
- [Roadmap](docs/roadmap.md) — what is still open.
- [Apply a template update](docs/how-to/apply-template-update.md) — Agent-owned merge from
  downloaded release snapshots.

## For maintainers

The behavior suite is the reference behavior gate. It normalizes a temporary copy of the
checkout, so it can run on the template or on a configured workspace:

```text
python -m pip install -r tests/requirements.txt
python -B -m pytest -q -n 8
python -B tools/tools.py check
```

`check` is the structural gate over the current tree; pytest is the reference implementation's
behavior gate and resets instance-owned configuration and records only in its temporary copy. A
configured workspace can run both; it needs `check` for its own configuration and records. CI
runs both gates on the template. Design reasons are in
[docs/explanation/philosophy.md](docs/explanation/philosophy.md) and
[tool-design.md](docs/explanation/tool-design.md); the tool interface is the [output
contract](docs/reference/output-contract.md); decisions are in
[docs/decisions/](docs/decisions/).

## License

MIT. See [LICENSE](LICENSE).
