# check — aggregate workspace gate

`check` is the workspace's green gate. It owns no area, no record and no state
machine; it aggregates the checks exported by every tool and owns the
repository-level contracts that no single tool owns, including the workspace
session registry contract.

## Start

`check` is startup step 30: run `python tools/tools.py check` as the baseline before changing
anything, so a pre-existing failure is not attributed to your work. Read findings on stdout;
report a failed startup step to the owner and follow this README, and name any remaining problem
by path and cause. A red `check` is not done at Finish either. `check` is offline and never runs
an update check. It modifies no authored file or workspace record; its ephemeral writes are the
`host check` probe under `tmp/cache/host/`, the state write lock under `tmp/cache/state/`, and,
when identity is enabled, the identity write lock under `tmp/cache/identity/` (see
[Command](#command) and the [state README](../state/README.md) and
[identity README](../identity/README.md)).

## Finish

`check` is finish step 10: `python tools/tools.py finish` includes
`python tools/tools.py check` as its first step, so a finish view is never empty in this
workspace. Run the finish view before reporting as the final closure gate over the current tree;
read findings on stdout, report a failed finish step to the owner and follow this README, and
name any remaining problem by path and cause. The gate remains read-only over authored files and
records, and its documented ephemeral lock/probe mechanics are unchanged (see [Command](#command)).
`check` does not replace the whole finish view: carry out every enabled optional tool's finish
step in ascending order. A red `check` is not done. Its ephemeral tool locks and host probe are
runtime mechanics, not authored changes.

## Shape

```text
tools/check/
├── tool.toml
├── check.py          aggregate runner
├── checks/
│   ├── architecture.py  tool tables, owner docs and order surfaces
│   ├── cache.py      bytecode and cache placement
│   ├── docs.py       docs layout and ADRs
│   ├── identity_links.py  offer-to-handoff cross-area links
│   ├── links.py      authored relative links
│   ├── protocols.py  tool protocol posture and protocol manifests
│   ├── session_registry.py  workspace session registry contract
│   ├── skills.py     self-contained skill packages
│   └── stm.py        protocol STMs: structure and manifest agreement
└── README.md
```

`tool.toml` declares `protocol = "none"`: check has no persistent state or lifecycle.

## What it checks

- every discovered tool's exported `check(ctx)` result, including each owner's generated-view
  comparison against a fresh render (state and identity folds, memory `GEN`, handbook `INDEX`/
  `ROUTES`, tmp `GEN`); generated Markdown views follow the
  [view format](../../docs/reference/view-format.md) and `check` never rewrites a view;
- the docs layout, page H1s, ADR numbering and supersession links;
- docs/router navigation: `ROUTE-1` every how-to is named in the router, `ROUTE-2` the README
   links the router, `ROUTE-4` the AGENTS Start section has a numbered step containing
   `python tools/tools.py startup` that requires the ascending order shown, and `ROUTE-5` the
   AGENTS Finish section has a numbered step containing `python tools/tools.py finish` that
   requires the ascending order shown;
- the startup contract: `ROUTE-3` (workspace only; finding path `tools/handbook/tool.toml`)
   checks that the generated startup steps include `handbook routes`; `STARTUP-1` checks the static
   `startup_order` declarations: positive integers (not booleans), unique across tool manifests,
   disabled optional tools and kernel-owned steps, with no required params and no required
   session, no mutation on an optional tool's startup command, and no `startup_order` in any
   `protocol.toml` command (tool.toml commands only); a required startup command may write only
   documented disposable cache;
   kernel discovery rejects invalid or colliding declarations—including a dynamic
   `extra_commands` declaration—with exit 2 before dispatch; `STARTUP-2` checks that every tool
   declaring a startup command has a `## Start` section in its owner README and that the owner
   document of every kernel-owned startup step (currently `tools/README.md`) has one;
- the finish contract: `FINISH-1` checks static `finish_order` declarations with the same
   positive-integer, per-phase uniqueness (tool manifests, disabled optional tools and kernel
   steps), no-required-params and no-session rules, adds that every finish command has
   `mutates = false`, and rejects `finish_order` in protocol manifests; `FINISH-2` checks that
   every tool declaring a finish command has a `## Finish` section in its owner README and that
   any kernel-owned finish step's owner document has one (none currently). `AGENTS.md` Finish
   runs the generated view and carries out its steps in ascending order;
- Python bytecode and tool caches outside `tmp/`;
- every tool's `protocol` posture: `none`, one root protocol, or `protocols/`;
- protocol manifests and their paired STMs: names, states, initial/terminal, events and commands;
- no orphan protocol manifest or STM, and no STM without a protocol;
- the workspace session registry (`.agents/sessions.md`): row shape, unique sessions, RFC 3339
  `first_seen` and nondecreasing order (`LEDGER-*`); the kernel writes it and the check tool owns
  the contract and report, without writing it;
- `.agents/skills/`: directory, frontmatter, body sections, resources and
  self-containment rules;
- authored relative Markdown links: target exists and stays inside the repository.
- identity-to-state links: every `offer` event line in a tenure record's `Events` log names an
  existing state handoff with protocol `handoff`, and that handoff's `written_by` equals the offer
  event's actor session. Identity itself validates only the HND format; this cross-area rule
  belongs to aggregate `check`.
- the tool order contract: `ARCH-1` checks the `## Tools` tables in architecture, README and
  roles (membership, canonical order, required/optional claims); `ARCH-2` checks every tool has
  an owner `README.md`; `ARCH-3` checks `[tools.<name>]` and `[ids.prefixes]` in `config.toml`
  (known names, canonical order, and no `enabled` key for a required tool); `ARCH-4` checks
  every optional tool's `## Enablement` contract: the required H3 structure, non-empty sections,
  paired `[tools.<name>]`/flag blocks, the Markdown policy link, and that non-optional tools do
  not declare it. `ARCH-4` skips code fences when parsing headings and links.

A broken tool check is reported as `CHECK-1` or `CHECK-2`; it does not hide the
remaining checks. The ownership decision is recorded in
[ADR 0017](../../docs/decisions/0017-check-owns-repository-contracts.md).
The session registry's cross-area ownership is recorded in
[ADR 0035](../../docs/decisions/0035-session-registry-is-a-check-owned-contract.md).

## Command

```text
python tools/tools.py check
```

No arguments. Exit code:

- `0` — all aggregated checks passed;
- `1` — at least one problem was reported.

The gate does not modify authored files or records. It reads the session registry and never writes
or locks it; the kernel writer holds the lock under `tmp/cache/kernel/`. The aggregate also runs
state checks, which take state's write lock at `tmp/cache/state/state.lock` (see the
[state README](../state/README.md)), and, when identity is enabled, identity checks, which take
identity's write lock at `tmp/cache/identity/identity.lock` (see the
[identity README](../identity/README.md)). Besides those ephemeral locks, the only write in a
check run is the `host check` probe under `tmp/cache/host/`, removed in `finally`; a cleanup
failure is reported as a problem. The output
location contract is in
[ADR 0034](../../docs/decisions/0034-tool-output-has-one-deterministic-location.md); the read-only
ownership rule remains [ADR 0017](../../docs/decisions/0017-check-owns-repository-contracts.md).

Some history rules cannot be proved from the tree (append-only, no deletion and
no renaming). The output names what the current run did not verify and points at
git history as the evidence; a green result never claims more than it proved.

The protocol checks use the `PROTO-*` and `STM-*` families. `STM-1` (the old
tool-level `stm` declaration) is retired; `PROTO-1` owns the tool posture.
The general contract is [`docs/reference/protocol.md`](../../docs/reference/protocol.md).

## Extending

Add a tool or protocol check in that tool, not in `check.py`. Add a
repository-wide contract under `checks/` only when no single tool owns it.
