# 0044 — Harness runtime temp stays outside the workspace

- **Status:** Accepted
- **Date:** 2026-12-26
- **Supersedes:** —
- **Superseded by:** —

## Context

The owner observed DeepSeek Harness sessions using the C-drive OS temp directory while working in
an agent-workspace specialization, and expected workspace `tmp/`. An audit of DSH 0.3.0-rc.5 and
the OS temp directory found a different ownership split: agent-workspace's own tools keep their
probes and caches under `tmp/cache/<tool>/` (or a scratch entry), while DSH's runtime creates
private per-session change snapshots, spill files for oversized command output, sandbox private
temp and similar artifacts under the OS temp directory. Those artifacts are not workspace records:
their names, lifetimes and cleanup belong to the harness.

The same audit found accumulation in the harness's own areas (old change snapshots and completed
subprocess spill files), and found that the workspace contract said "runtime scratch is `tmp/`"
and "tool-owned caches and transient probes live under `tmp/cache/<tool>/`" without naming the
harness-owned class. ADR 0034 already made an exception for agent probes that must not enter the
workspace; the boundary was real but not written at the point where an agent or owner would see
it.

## Decision

- **Two owners, two temp classes.** Workspace-owned scratch belongs in
  `tmp/scratch/<SCR…>/`; regenerable workspace tool output belongs in `tmp/cache/<tool>/`.
  Harness-owned runtime temp — for example change snapshots, spilled command output, private
  sandbox directories, screenshot helpers or locks — lives outside the workspace, under the OS
  temp directory or a harness-configured cache. It is not a workspace area and never becomes a
  workspace record or deliverable.
- **Do not redirect the harness into workspace `tmp/`.** A harness process serves multiple
  workspaces and sessions; its temp is usually private, session-scoped and possibly sensitive.
  Workspace `tmp/` is gitignored only in agent-workspace, may be cleaned by its owning tool at any
  time, and is not guaranteed to exist or be writable for arbitrary projects. Changing `TEMP` to
  a workspace path would mix sessions, pollute git status/snapshots, steal cleanup authority and
  make harness internals depend on workspace conventions. The two have different lifecycles and
  must not be merged.
- **Workspace tools never clean external temp.** `tmp`, `check` and the other workspace tools
  operate only inside the checkout. `tmp cache clean` and deleting `tmp/` do not touch the OS temp
  directory or a harness cache. Harness-owned directories are cleaned by their harness, a
  deliberate owner-approved maintenance action, or the OS — never implicitly by a workspace tool.
- **Agent probes: workspace first, system temp by exception.** Agent-authored temporary material
  belongs in a `tmp/scratch` entry when it is part of workspace work. The system temporary
  directory is allowed only for transient material that must not enter the workspace; the agent
  removes its own probes, and no durable record or deliverable may depend on their location.
  Harness-owned temp is not the agent's probe and is not something an agent claims in `tmp/`.
- **The contract names both boundaries.** `AGENTS.md`, `tools/tmp/README.md`,
  `docs/reference/host-facts.md` and `docs/reference/architecture.md` qualify "runtime scratch"
  as workspace-owned and state that harness temp is outside it. A `tmp/scratch` `NOTE.md` is
  disposable workspace scratch, and handbook pages are owner-authored workspace records; neither
  is an OS-temp spill.
- **Handling harness accumulation is separate work.** DSH exposes limited temp roots and cleanup
  (for example spill configuration) and has hard-coded session/snapshot roots; changing those is
  harness configuration or upstream work, not an agent-workspace tool feature. Any cleanup of
  existing harness temp directories is a deliberate, prefix-scoped, owner-approved maintenance
  action outside this workspace contract and is not performed by this change.

## Rationale

- Location follows ownership. A harness-private snapshot is not a workspace artifact, even when
  its content came from workspace files; treating every temp byte as workspace scratch confuses
  authority, privacy and cleanup.
- Keeping the harness outside the checkout keeps arbitrary projects safe: an agent-workspace
  specialization can ignore `tmp/`, but other repositories, read-only checkouts and non-git
  directories cannot be assumed to. OS temp is available independently of the checkout.
- Writing the exception explicitly removes the false expectation behind "shouldn't it use our
  tmp?" without weakening `tmp`'s own rule: workspace scratch still goes to `tmp/scratch`, and
  workspace tool output still goes to `tmp/cache/<tool>/`.
- A separate harness cleanup path lets retention be chosen by the owner of that data without
  giving workspace commands authority over files outside the workspace.

## Consequences

- The workspace contract and owner pages now name harness-owned runtime temp explicitly; no tool
  behavior or area layout changes, and no harness temp is moved, deleted or redirected.
- Agents must not set `TEMP`/`TMP` to a workspace path, copy harness temp into `tmp/`, cite it as
  durable evidence, or clean it with `tmp cache clean`. They still keep their own workspace probes
  in `tmp/scratch` and remove temporary probes they create in the system temp directory.
- A clean checkout still passes with no `tmp/` and with no knowledge of the harness. The
  workspace `check` remains offline and cannot inspect OS temp; that boundary is a contract and
  maintenance responsibility, not a workspace gate.
- The audit's unrelated findings remain separate: old harness temp accumulation needs a
  harness-side fix or an approved cleanup list; no such deletion is authorized by this ADR.

## Revisit when

- the harness exposes a supported per-workspace runtime temp root or a safe, scoped cleanup
  interface;
- a workspace-owned tool needs to pass a large temporary artifact to the harness and cannot
  express it as scratch, cache or a deliverable;
- the owner explicitly chooses a harness-cache location that is inside a workspace for a
  specifically configured setup, with its own ownership, ignore and cleanup contract;
- cross-area temp provenance becomes necessary for auditing, in which case the harness and
  workspace must agree on an explicit manifest rather than sharing a folder by accident.
