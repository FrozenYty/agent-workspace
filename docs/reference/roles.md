# Tools, areas and roles

This page maps the workspace's tools to the areas they own and their owner documents. The layers
and file tree live in [architecture.md](architecture.md); record fields, states and commands live
in each protocol's reference or tool README.

## Tools

Tools are listed in the canonical order defined by
[architecture.md](architecture.md): foundation tools declared by `base_order` (`host`, `check`),
then other required tools (`state`, `tmp`), then optional tools (`handbook`, `identity`,
`memory`). Required and optional tools insert by name; only foundation tools declare
`base_order`.

| Tool | Required? | Area | Role | Owner document |
|---|---|---|---|---|
| host | required (base) | — | Filesystem, clock, environment, session and advisory-lock ports. | [tools/host/README.md](../../tools/host/README.md) |
| check | required (base) | — | Aggregates tool checks and the repository contracts; the green gate. | [tools/check/README.md](../../tools/check/README.md) |
| state | required | `.agents/state/` | Records current work truth through task, handoff and succession protocols; generates current and history views. | [tools/state/README.md](../../tools/state/README.md) |
| tmp | required | `tmp/` | Disposable scratch entries and regenerable caches; never a deliverable. | [tools/tmp/README.md](../../tools/tmp/README.md) |
| handbook | optional | `.agents/handbook/` | User-owned local facts, policies and files, self-registered by key. | [tools/handbook/README.md](../../tools/handbook/README.md) |
| identity | optional | `.agents/identity/` | One durable persona, its card and lease; not a knowledge store. | [tools/identity/README.md](../../tools/identity/README.md) |
| memory | optional | `.agents/memory/` | Evidence-backed reusable claims with review, citations and session recall checklists. | [tools/memory/README.md](../../tools/memory/README.md) |

The five areas are `state`, `tmp`, `handbook`, `identity` and `memory`, in that order. `host` and
`check` are tools without an area.

## Ownership

- Each tool owns its area, commands and checks; it does not import another tool's internals.
- `state` and `tmp` always exist. Optional areas are created only when their tool is enabled and
  stay absent when disabled.
- Records are authored or appended through their owning tool; generated views are read, never
  hand-edited.
- Skills are methods, not tools; `check` is the aggregate gate, and `host` exposes the base ports.
