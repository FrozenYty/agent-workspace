# check — aggregate workspace gate

`check` is the workspace's green gate. It owns no area, no record and no state
machine; it aggregates the checks exported by every tool and adds the
repository-level contracts that no single tool owns.

## Shape

```text
tools/check/
├── tool.toml
├── check.py          aggregate runner
├── checks/
│   ├── cache.py      bytecode and cache placement
│   ├── docs.py       docs layout and ADRs
│   ├── links.py      authored relative links
│   ├── skills.py     self-contained skill packages
│   └── stm.py        STM declarations and structure
└── README.md
```

`tool.toml` declares `stm = "none"`: check has no persistent state or lifecycle.

## What it checks

- every discovered tool's exported `check(ctx)` result;
- the docs layout, page H1s, ADR numbering and supersession links;
- Python bytecode and tool caches outside `tmp/`;
- every tool's STM declaration and matrix structure;
- `.agents/skills/`: directory, frontmatter, body sections, resources and
  self-containment rules;
- authored relative Markdown links: target exists and stays inside the repository.

A broken tool check is reported as `CHECK-1` or `CHECK-2`; it does not hide the
remaining checks. The ownership decision is recorded in
[ADR 0017](../../docs/decisions/0017-check-owns-repository-contracts.md).

## Command

```text
python tools/tools.py check
```

No arguments. Exit code:

- `0` — all aggregated checks passed;
- `1` — at least one problem was reported.

Some history rules cannot be proved from the tree (append-only, no deletion and
no renaming). The output names what the current run did not verify and points at
git history as the evidence; a green result never claims more than it proved.

## Extending

Add a tool or protocol check in that tool, not in `check.py`. Add a
repository-wide contract under `checks/` only when no single tool owns it.
