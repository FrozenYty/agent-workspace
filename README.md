# agent-workspace

A personal, checkout-run workspace for one agent: state records, optional
session identity, optional semantic memory, disposable scratch, and the checks
that keep them honest.

This is a workbench and a record of experience, not a Python package. Clone it,
read it, copy what is useful, and specialize `config.toml` for an instance.

## Run

Requires Python 3.11+ (`tomllib` is used directly).

```text
python tools/tools.py --help
python tools/tools.py check
python tools/tools.py spec
```

The root command is `workspace` by default:

```text
workspace state read
workspace host check
workspace check
```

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

`workspace check` is the structural gate over the current tree. `pytest` is the reference
implementation's behavior gate. A configured workspace only needs `workspace check` and its
optional-tool checks; a code or test change needs both gates.

## Layout

```text
AGENTS.md          the checkout-run workspace contract
config.toml        host, root command, ids, tool enablement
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

`identity`, `memory` and `handbook` are optional and disabled in this template.
Enabling identity also registers the state succession protocol; after enabling,
run `state fold` and `identity fold`.

## Status

The foundation is usable and checked. A real DSH instance runs on the base host
through its session-environment binding, and the timestamp and ID standards are
settled. The launcher install and the first end-to-end test are the next
concrete gaps. See [docs/roadmap.md](docs/roadmap.md).

## License

MIT. See [LICENSE](LICENSE).
