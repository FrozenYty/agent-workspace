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

- `name` matches the directory, is lowercase, has 1–3 hyphen-separated words,
  contains no `and`, and is at most 64 characters;
- `description` is required and at most 1024 characters;
- no other frontmatter fields are accepted.

The body is self-contained:

```text
H1
intro paragraph
## When to use
## When not to use
[## Before you start]
## Method
## Done when
## Failure modes
[## Example]
[## Resources]
```

`When to use`, `When not to use`, `Method`, `Done when` and `Failure modes` are
required. `Method` has at least two numbered steps. `Done when` and `Failure
modes` have at least one bullet each. `Done when` must describe observable,
re-runnable evidence.

Every relative link and resource must stay inside the skill directory. A skill
may name workspace paths as inputs, but it must not require a repository document
to be understood or executed.

## Loading

A harness that supports Agent Skills discovers the frontmatter, loads the body
on demand, and resolves resources relative to the skill directory. A harness
without discovery can read the same files directly. The workspace does not
provide a second loader or catalog.

## Check

`workspace check` validates the skills contract through
`tools/check/checks/skills.py`. It is static: it does not load a model, execute a
script or judge whether the method works.

The two initial skills are `session-lifecycle` and `state-transition-matrix`.
