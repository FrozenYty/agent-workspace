# 0018 — Subject layers under docs types

- **Status:** Accepted
- **Date:** 2026-12-12
- **Supersedes:** 0005
- **Superseded by:** —

## Context

ADR 0005 established type-first documentation: the question a page answers decides its type, and a
new page is a file in an existing type directory. That rule kept the corpus flat and kept the type
boundary visible.

A family can now grow inside one type. Skill evaluation needs one case page per skill; the pages all
answer the same kind of question, share one subject, and will be added as skills are added. Keeping
them as `reference/skill-eval-memory.md`, `reference/skill-eval-identity.md` and so on would make the
type root a list of long compound names. Keeping them in one page would make a central file grow
with every skill.

The alternative — letting each page create its own directory — would turn the type directory into a
tree with no rule. The subject layer must be optional, shallow and earned by a family, not by a
single page.

## Decision

`docs/` keeps two orientation pages at its root and four type directories: `explanation/`,
`reference/`, `how-to/` and `decisions/`. The type is still the first layer. There is no tutorial
directory: the readers are agents and one owner, not a class of learners.

A type directory may contain at most one subject layer:

```text
docs/<type>/<subject>/<page>.md
```

A subject directory is allowed only when all of these hold:

- it holds at least two Markdown pages;
- every page in it belongs to that type;
- the pages share one stable subject, not a status, tool, version or temporary arrangement;
- its name is lowercase and hyphenated, naming the subject rather than the type;
- it has no `README.md` or index page;
- it has no further directories;
- it is reachable from the router or an existing owner page.

A single page stays at the type root. If a subject falls back to one page, the page moves to the
type root and the subject directory disappears.

`decisions/` remains flat. An ADR's identity is its four-digit number, so a subject layer would add
path depth without helping discovery. A type with its own global naming contract stays flat until a
new decision changes that contract.

No hand-maintained index of the documentation corpus exists. A subject directory is a list by its
files; the router names the subject, not every page inside it.

## Rationale

- A subject layer is earned by a family of pages, not by one page that wants a shorter path.
- One optional layer keeps `docs/<type>/<subject>/<page>.md` shallow and predictable.
- The rule is written for any type and any subject; `skill-evals` is an example, not a special case.
- A page that moves breaks links; a page added inside an existing subject does not.
- No README or index prevents a second catalog beside the directory listing.

## Consequences

- `python tools/tools.py check` verifies the structural rules: one subject layer, at least two pages, no
  README/index, no nested directory and a lowercase-hyphenated subject name. It does not verify that
  the subject is genuinely cohesive or reachable; the router and review own that.
- A new family costs one subject directory and one owner link.
- A one-page subject is rejected rather than allowed to become a permanent empty layer.
- ADR 0005 is superseded; this page owns the current docs layout rule.

## Revisit when

- a subject needs a second layer, or two types need to share one subject directory;
- a type acquires a global naming contract like the ADR numbering;
- the router itself becomes an index instead of a route by question.
