# 0042 — Version surfaces read the root VERSION file

- **Status:** Accepted
- **Date:** 2026-12-26
- **Supersedes:** —
- **Superseded by:** —

> Helper spelling updated by [ADR 0045](0045-inject-the-workspace-root-and-run-tests-in-process.md):
> `read_version_tag(path)` / `display_version(path)` take an explicit VERSION path; the root-bound
> kernel and update tool supply `<ctx.root>/VERSION`. The version-record decision is unchanged.
>
> Amended by [ADR 0047](0047-adopt-a-tool-output-contract.md): user-facing version surfaces now
> use the `v`-prefixed release-tag spelling (`workspace v0.5.0`, `spec.version` `"v0.5.0"`),
> matching `VERSION`, annotated tags and `update status`. `lib.root_version(path)` is the single
> reader (the `display_version` helper was renamed `root_version`); the bare-SemVer display
> variant described below is retired. The single-version-record and validation rules remain.

## Context

ADR 0041 made the root `VERSION` file the only local version record and introduced the `update`
tool, which reads it for release status. The kernel still had a hard-coded `VERSION = "0.1.0"`
constant from before that release contract existed. When the v0.1.1 release changed `VERSION`, the
command surface continued to print `workspace 0.1.0` and `spec.version` reported `"0.1.0"`, while
`update status` and the file itself said `v0.1.1`. Tests pinned the old constant, so the gate stayed
green. A user found the drift in normal use.

Two sources for one fact will drift again at the next release; a comment telling maintainers to
update both is not a check. The version surfaces must read the one local version record, validate
it the same way the update tool does, and fail visibly when it is missing or malformed.

## Decision

- Remove the code constant. `tools/lib.py` owns `VERSION_TAG_RE`, `read_version_tag(path)` and
  `display_version(path)`: they read the given workspace `VERSION`, accept one annotated SemVer tag line
  (`vMAJOR.MINOR.PATCH[-prerelease]`, including the prerelease leading-zero rule), and return the
  tag or its display form without the leading `v`.
- `python tools/tools.py --version`, `python tools/tools.py version` and `spec.version` read
  the root `VERSION` through `lib.display_version(<root>/VERSION)`; they report bare SemVer (`0.1.1`) while the file and
  `update status` keep the tag spelling (`v0.1.1`). `--version` still runs before config and tool
  loading; missing or invalid `VERSION` exits 2 with the workspace error instead of a traceback.
- `tools/update/update.py` uses the same tag regex and reader (`lib.read_version_tag(<root>/VERSION)`), then
  parses the returned tag for SemVer ordering. Release comparison, the displayed version and
  `spec.version` cannot disagree about the version value.
- Tests derive the expected display from the workspace's `VERSION` instead of hard-coding `0.1.0`.
  A test rewrites `VERSION` to a new prerelease and requires both `--version` and `spec.version`
  to follow it; another covers missing, non-SemVer and leading-zero-prerelease inputs.
- Document the surface in `tools/README.md`. This corrects the implementation of ADR 0041's
  single-version-record decision; it does not change the release or tag process, the `update`
  command contract or any workspace record.

## Rationale

The root `VERSION` is already the release identity a checkout is based on and the value `update`
uses. Reading it directly is the smallest design that can be correct: a release bump changes one
file and every version surface follows. Validation in the shared helper makes invalid input fail
as a usage error and keeps the kernel, spec and update tool aligned.

The display deliberately omits the leading `v` to preserve the existing command-surface spelling
(`workspace 0.1.1`) and to keep `spec.version` a numeric SemVer value for callers; `VERSION` and
`update status` continue to use the exact tag spelling. Tests now tie the display to the file, so
the next version bump cannot silently leave an old constant behind.

## Consequences

- `tools/tools.py` has no version literal. `tools/lib.py` is the one reader; it shares the tag
  grammar with `tools/update/update.py` (`SEMVER_RE = lib.VERSION_TAG_RE`).
- `--version` and `spec.version` become `0.1.1` for a checkout whose `VERSION` is `v0.1.1`.
  Callers that relied on the old hard-coded `0.1.0` get the actual checkout version, which is the
  intended contract. The `v` prefix remains in `VERSION`, `update status` and tags.
- A missing, empty or malformed `VERSION` now makes both version surfaces exit 2 with a clear
  error; `check` still reports the same condition through `update`'s local check. Valid checkouts
  are unaffected.
- This fix does not itself change `VERSION` or create a release. A checkout based on v0.1.1 shows
  `0.1.1` after it takes this change; delivering the fix to existing specializations through
  `update` requires the next tagged template release.

## Revisit when

Revisit if build metadata becomes part of a release tag, if a second version-like identity is
introduced, or if callers need a structured version object rather than the display string. The
underlying rule stays: read the single local version record rather than maintaining a constant.
