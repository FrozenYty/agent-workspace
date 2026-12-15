# agent-workspace

A personal, checkout-run workspace for one agent: state records, optional
session identity, optional semantic memory, disposable scratch, and the checks
that keep them honest.

This is a workbench and a record of experience, not a Python package. Clone it,
read it, copy what is useful, and specialize `config.toml` for an instance.

## Tools

Tools follow one canonical order derived from their manifests: foundation tools first (declared by
`base_order`; currently `host`, `check`), then the other required tools alphabetically (`state`,
`tmp`), then optional tools alphabetically (`handbook`, `identity`, `memory`). New required or
optional tools insert by name; a new foundation tool declares `base_order`. The same order is
used by `spec`, `--help`, this table and the [tools, areas and roles reference](docs/reference/roles.md).

| Tool | Required? | Area | What it is for |
|---|---|---|---|
| host | required (base) | — | filesystem, clock, session and advisory-lock ports |
| check | required (base) | — | aggregate check over tools, docs, caches, links, protocols and skills |
| state | required | `.agents/state/` | current work truth: tasks, handoffs, successions and generated views |
| tmp | required | `tmp/` | disposable scratch and regenerable caches |
| handbook | optional | `.agents/handbook/` | local facts, policies and files, self-registered by key |
| identity | optional | `.agents/identity/` | one durable persona and its lease |
| memory | optional | `.agents/memory/` | evidence-backed reusable claims with review and citations |

The five areas are `state`, `tmp`, `handbook`, `identity` and `memory`; `host` and `check` are
tools without an area.

## Run

Requires Python 3.11+ (`tomllib` is used directly).

```text
python tools/tools.py --help
python tools/tools.py check
python tools/tools.py spec
```

`python tools/tools.py` is the entry; there is no installed command and no launcher to install.
The examples in this repository use that form. `workspace` is the internal identifier generated
views print, not a command to run; a user who wants a short name adds a shell alias or function
outside the repository.

`tmp/` is runtime scratch and is gitignored. Python bytecode is never written
by the tools.

## Test the reference checkout

The behavior suite is for maintainers of `agent-workspace`. It copies the tree and assumes a
pristine template; it is not part of configuring a working workspace.

```text
python -m pip install -r tests/requirements.txt
python -B -m pytest
python -B tools/tools.py check
```

`python tools/tools.py check` is the structural gate over the current tree. `pytest` is the
reference implementation's behavior gate. A configured workspace only needs
`python tools/tools.py check` and its optional-tool checks; a code or test change needs both gates.

## Layout

```text
AGENTS.md          the checkout-run workspace contract
config.toml        host, internal identifier, ids, tool enablement
docs/              explanation, reference, how-to, decisions
.agents/state/     records of what is true now
.agents/sessions.md  workspace-wide session ledger
.agents/skills/    self-contained method packages
.agents/handbook/  optional self-registering local knowledge
tools/             kernel, host, tools and their owner READMEs
tests/             behavior suite: unit, integration, e2e when present
pytest.ini         test configuration; caches live under tmp/cache/pytest
tmp/               runtime scratch, gitignored
```

`handbook`, `identity` and `memory` are the three optional tools and are disabled in this
template. Enabling identity also registers the state succession protocol; after enabling, run
`state fold` and `identity fold`.

## Status

The foundation is usable and checked. A real DSH instance runs on the base host
through its session-environment binding, the entry is `python tools/tools.py`,
and the timestamp and ID standards are settled. The first end-to-end test and a
second host are the next concrete gaps. See [docs/roadmap.md](docs/roadmap.md).

## License

MIT. See [LICENSE](LICENSE).
