# Skills

Skills are portable, self-contained method packages under `.agents/skills/`.
They are not state, memory, tmp or tool documentation.

## Shape

```text
.agents/skills/
└── <name>/
    ├── SKILL.md
    ├── references/      optional
    ├── scripts/         optional
    └── assets/          optional
```

- one method per directory;
- one level only; no nested skills;
- no index, no README and no generated catalog at the skills root;
- resources are created only when they contain files.

## Format

`SKILL.md` starts with frontmatter:

```yaml
---
name: session-lifecycle
description: Keep a session's work findable and leave a written hand-off.
---
```

The required fields follow the Agent Skills specification:

- `name` matches the directory, is lowercase, uses letters, digits and hyphens,
  does not start or end with a hyphen, has no consecutive hyphens, and is at most
  64 characters;
- `description` is required and at most 1024 characters.

The standard optional fields (`license`, `compatibility`, `metadata`,
`allowed-tools`) are accepted by the format but are not used here. Unknown
top-level fields are ignored for forward compatibility. Workspace skills should
normally keep the header to `name` and `description`.

A description containing `: ` must be quoted. Prefer an em dash (`—`) for an
internal pause; do not substitute a semicolon for a colon. A YAML block scalar
(`>-` or `|`) is accepted for a longer description.

## Naming

A name is an identity, not a status. It names the method, not the capability that
enables it.

Hard rules are the Agent Skills rules above. The rest is house style, not a
format contract:

- prefer two or three words that name a domain and a practice;
- a noun phrase is the usual form; a verb phrase is allowed when the action is
  the method;
- do not encode `optional`, `required`, `enabled`, a tool name, a harness name,
  or a version;
- one method per name; no `and`;
- the name should distinguish its neighbours, not summarize the body.

## Body

The body is self-contained:

```text
H1
intro paragraph
## When to use
## When not to use
## Before you start
## Method
[## Rework and escalation]
## Done when
## Failure modes
[## Example]
[## Resources]
```

`When to use`, `When not to use`, `Before you start`, `Method`, `Done when` and
`Failure modes` are required. `Method` has at least two numbered steps. `Done
when` and `Failure modes` have at least one bullet each. `Done when` must describe
observable, re-runnable evidence.

`Rework and escalation` is optional. When present, it sits after `Method` and
before `Done when`; it states what the executor may resolve locally and what
must be escalated.

`Before you start` states the inputs, access, and optional capability checks a
reader must satisfy first. An optional capability is detected at runtime
(`workspace spec`); if it is absent, stop instead of creating the area or falling
back to another store.

`Resources` is required when `references/`, `scripts/` or `assets/` contain
files. It is a markdown table:

```markdown
| Resource | Use when |
|---|---|
| `references/entry.md` | Authoring a new entry. |
```

Every resource file must appear in that table. Every relative link and resource
must stay inside the skill directory. A skill may name workspace paths as inputs,
but it must not require a repository document to be understood or executed.

## Loading

A harness that supports Agent Skills discovers the frontmatter, loads the body
on demand, and resolves resources relative to the skill directory. A harness
without discovery can read the same files directly. The workspace does not
provide a second loader or catalog.

## Check

`workspace check` validates the skills contract through
`tools/check/checks/skills.py`. It is static: it does not load a model, execute a
script or judge whether the method works.

## Evaluation

Behavior is a separate question from package shape. Selection, method execution
and the final artifact are evaluated manually with a real harness and a
disposable workspace. The protocol is [Evaluate a skill](../how-to/evaluate-a-skill.md);
the cases are grouped under [skill-evals/](skill-evals/), one file per skill.

The shipped skills are:

- `session-lifecycle`
- `state-transition-matrix`
- `memory-lifecycle`
- `identity-lifecycle`
- `research-workflow`
- `subagent-workflow`

The package decision is recorded in
[ADR 0016](../decisions/0016-skills-are-self-contained-packages.md).
