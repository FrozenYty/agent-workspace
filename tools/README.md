# tools — policy

`tools/` holds the workspace's programs. It is source only: no cache belongs here.

## Shape

Each tool is a directory with `tool.toml` and an entry module:

```text
tools/<tool>/
  tool.toml      manifest: name, summary, entry, commands
  <tool>.py      HANDLERS, extra_commands(), check()
  README.md      the tool's contract
```

The kernel (`tools/tools.py`) discovers tools, validates manifests, builds the command tree and
dispatches. Tool modules share `tools/lib.py`; they do not import one another's internals.

`tools/launcher/` is not a tool: it holds command templates and has no `tool.toml`. See its
[README.md](launcher/README.md).

`tools/host/` is the one base tool: it imports the standard library only, owns the filesystem,
clock, environment and session ports, and knows no record, identity or other tool. `lib` depends
on the host; other tools use the host through their context. A tool never reads the session
environment or replaces files directly.

A tool may add adapter directories of its own (`kinds/`, `sources/`). The engine is fixed; the
adapters are discovered. This is the pattern set by state, memory and tmp.

## Caches

- Python bytecode is never written: every tool sets `sys.dont_write_bytecode` before importing
  its own modules, and the launchers set `PYTHONDONTWRITEBYTECODE=1`.
- A `__pycache__` or `.pyc` outside `tmp/` is a check failure, not an ignore rule.
- Other caches live under `tmp/cache/<tool>/`. Tools default to no cache; an opt-in cache
  belongs there, never beside the source.
- `tmp/` is the only regenerable root. There is no top-level `.cache`.

This keeps `tools/` diffable and makes every cache disposable with `tmp cache clean`.
