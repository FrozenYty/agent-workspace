# 0016 — Skills are self-contained method packages

- **Status:** Accepted
- **Date:** 2026-12-11
- **Supersedes:** —
- **Superseded by:** —

## Context

The workbench needs reusable methods: how to run a session, design a state matrix, curate memory,
operate an identity lease, research a question, and use subagents. The earlier workspace kept
methods as prompt files; the repository had no format contract and no way to tell a complete method
from a pointer into documentation. Methods that depend on a repository page are not portable, and
methods for optional tools must not invent data when the tool is absent.

## Decision

- A skill is one directory under `.agents/skills/<name>/` with a `SKILL.md`; one method per
  directory, one level, no nested skills, no central index and no workspace loader.
- The required frontmatter is `name` and `description`. Standard optional fields are accepted for
  compatibility but are not used here. A description containing `: ` must be quoted.
- The body is self-contained and follows one skeleton: H1, intro, `When to use`,
  `When not to use`, `Before you start`, `Method`, `Done when`, `Failure modes`, then optional
  `Example` and `Resources`.
- Every relative link and resource stays inside the skill directory. `Resources` is a
  `Resource | Use when` table and must list every bundled file.
- A skill for an optional capability checks `python tools/tools.py spec` in `Before you start`. If the
  capability is disabled, it stops; it does not create the area or fall back to another store.
- `python tools/tools.py check` validates the package contract. It does not load a model, execute a script or
  judge whether the method works.
- The shipped skills are `session-lifecycle`, `state-transition-matrix`, `memory-lifecycle`,
  `identity-lifecycle`, `research-workflow` and `subagent-workflow`.
- There is no `tools/skills`; discovery and loading belong to the harness.

## Rationale

A skill is a method, not a document tree. Keeping its body and resources together makes it readable
without the conversation that produced it, portable between harnesses, and safe to ship with
optional tools. A structural check enforces the repeatable part; the quality of the method remains
an agent and review responsibility. The absence of a loader avoids a second catalog and a second
truth about which skills exist.

## Consequences

Skills can be audited statically and read by a harness without workspace code. They must keep their
own resources, and a method change is an edit to its package rather than a patch to a repository
page. A skill that needs a new optional capability must add the check instead of assuming it.

## Revisit when

Revisit when a real skill evaluation harness exists, when a method needs executable setup beyond
bundled scripts, or when multiple harnesses expose incompatible discovery rules that the repository
must bridge.
