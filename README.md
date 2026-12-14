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

The checkout ships two self-locating root wrappers, `workspace.cmd` (Windows) and `workspace`
(POSIX). From the checkout root:

```text
workspace state read        # cmd
.\workspace state read      # PowerShell
./workspace state read      # POSIX sh
```

No PATH install is needed; `python tools/tools.py ...` always remains available, and invoking a
wrapper from another directory still resolves this checkout.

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
workspace           POSIX root command wrapper
workspace.cmd       Windows root command wrapper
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
through its session-environment binding, the root wrappers ship with the
checkout, and the timestamp and ID standards are settled. The first end-to-end
test and a second host are the next concrete gaps. See
[docs/roadmap.md](docs/roadmap.md).

## License

MIT. See [LICENSE](LICENSE).
