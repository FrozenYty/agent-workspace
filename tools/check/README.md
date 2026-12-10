# check — aggregate workspace gate

`check` is the workspace's green gate. It owns no area, no record and no state
machine; it aggregates the checks exported by every tool and adds the
repository-level contracts that no single tool owns.

## Shape

```text
tools/check/
├── tool.toml
├── check.py       aggregate check + docs/cache/STM contracts
└── README.md
```

`tool.toml` declares `stm = "none"`: check has no persistent state or lifecycle.

## What it checks

- every discovered tool's exported `check()` result;
- the docs layout, page H1s, ADR numbering and supersession links;
- Python bytecode and tool caches outside `tmp/`;
- every tool's STM declaration:
  - `stm.md` exists and starts with `# matrix: `;
  - `protocols` means every state protocol has `stm.md`;
  - `none` means no tool-level `stm.md` is present.

The aggregate is also what `workspace check` calls. A tool or protocol should
put its own rule in its own `check()`, not here.

## Command

```text
workspace check
```

No arguments. Exit code:

- `0` — all aggregated checks passed;
- `1` — at least one problem was reported.

Some history rules cannot be proved from the tree (append-only, no deletion and
no renaming). The output names what the current run did not verify and points at
git history as the evidence; a green result never claims more than it proved.

## Extending

Add a tool or protocol check in that tool, not in `check.py`. Add a
repository-wide contract here only when no single tool owns it.
