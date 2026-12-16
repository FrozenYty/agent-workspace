# 0034 — Tool output has one deterministic location

- **Status:** Accepted
- **Date:** 2026-12-16
- **Supersedes:** —
- **Superseded by:** —

## Context

The workspace already assigned durable output to owner areas and regenerable caches to
`tmp/cache/<tool>/`, but the rules named only "caches". A tool's transient write probe had no
stated home. `host check` wrote `.host-check-*` at the repository root to prove the filesystem and
lock ports; it removed the directory with `ignore_errors=True`. When a confined Windows session
denied the write, the probe failed, the cleanup failed silently, and the directories remained at
the root. At the same time an agent following a diagnostic task wrote its own probe scripts
directly into `tmp/` root because the always-visible contract described `tmp/` as disposable work
while the layout lived only in the tool README. The root rule ("Do not leave a stray file") had no
generic verification, and the gate itself created the root residue.

A static allowlist of permitted root entries was rejected. It would teach the centre every root
name, require an edit for each new tool or root file, and would not make the next output location
local. The same reasoning rejects a per-tool output registry.

## Decision

- **Every write has one owner and one deterministic location.** Four classes cover the workspace:
  1. durable records and generated views live in the owning tool's area;
  2. tool-owned regenerable output — caches, probes, logs and temporary data — lives under
     `tmp/cache/<tool>/`;
  3. agent scratch and probes live in a `tmp/scratch/<SCR…>/` entry, or in the system temporary
     directory when they must not enter the workspace;
  4. the repository root is authored-only (plus the runtime `tmp/`); no generated file, cache,
     probe or log belongs there.
- **The tool-output location is derived from the owner name.** `tmp/cache/<tool>/` needs no
  registry: the cache kind discovers any valid key, `tmp list` shows it and
  `tmp cache clean <tool>` removes it. A new tool joins by using its own name; no kernel or check
  change is required. `pytest` and `coverage` are owner keys for test infrastructure; `host` is
  the key for the host tool's probe.
- **A probe is temporary; an empty cache directory is acceptable.** A tool removes its transient
  probe in `finally`; if removal fails, it reports the failure with the path and the recovery
  command instead of swallowing it. A leftover probe is a problem; an empty `tmp/cache/<tool>/` is
  not. `host check` uses `tmp/cache/host/`, never the root.
- **The read-only rule is about durable changes.** Checks do not modify authored files, records or
  generated views. `host check` may write its ephemeral probe under `tmp/cache/host/` and must
  remove it; a cleanup failure is a base problem. This clarifies
  [ADR 0017](0017-check-owns-repository-contracts.md) rather than changing its ownership split.
- **Guidance sits at the decision point.** The always-loaded workspace contract names the `tmp/`
  shape, the root boundary and the probe rule; the fast check messages name the managed
  locations; owner READMEs own the detailed contract. Tool authors declare write locations and add
  a test that no residue remains. [tools/README.md](../../tools/README.md) owns the generated-output
  contract; [tools/tmp/README.md](../../tools/tmp/README.md), [tools/host/README.md](../../tools/host/README.md)
  and the cache kind README own their details.
- **Verification is generic, not a static root allowlist.** Tests assert that `host check` and
  `check` leave the repository root unchanged (except the declared runtime `tmp/`), that the host
  probe is under `tmp/cache/host/`, and that cleanup failure is reported. CI runs `git status
  --porcelain` after pytest, coverage and `check` and requires a clean working tree. `check` does
  not enumerate root entries; the [AGENTS.md](../../AGENTS.md) finish rule asks for `git status
  --short` so an agent sees untracked root entries before reporting.
- **Coverage follows the same location rule.** `tests/coverage.ini` sets its data file under
  `tmp/cache/coverage/`; the README's manual commands pass the same config so the local recipe
  does not fall back to `.coverage` at the root.

## Rationale

- Location follows ownership, not a central list: a new tool or a new root file does not edit the
  check's centre. This matches [philosophy.md](../explanation/philosophy.md): the centre states how
  the parts meet and does not know their names.
- The incident had two causes and needed two fixes: a tool output without a home (`host` probe)
  and a rule that lived one hop away from the decision (agent scratch). Moving the probe fixes the
  first; putting the minimal rule in AGENTS and making failures actionable addresses the second.
- A cleanup failure that is swallowed turns a diagnostic into root pollution. Reporting it is
  what makes "the gate leaves no residue" an actual check rather than a hope.
- Generic tests and a clean-tree CI guard cover future outputs without naming them, while a
  hardcoded root allowlist would need maintenance for every legitimate root addition.

## Consequences

- `host check` creates `tmp/cache/host/` (possibly leaving it empty) and removes its probe
  directory in `finally`; a cleanup failure is an `fs.cleanup` base problem and `check` fails.
  A clean checkout can gain an ignored `tmp/` directory after `check`; `tmp cache clean host`
  removes the cache.
- New tools get `tmp/cache/<tool>/` automatically; `tmp list` and `tmp cache clean` discover
  them without a registry. Tool READMEs that write files declare their locations and add a
  residue test.
- `check` and `host check` keep the root clean in the reference suite; CI fails on any untracked
  or modified file left by the gates. The root can no longer silently collect `.host-check-*`
  directories in CI.
- The no-static-allowlist choice leaves a residual gap: an agent that ignores the guidance can
  still create an untracked root file in a live workspace; `git status --short` and guidance are
  the local signal. If that recurs, a derived root guard (for example, untracked non-ignored root
  entries against git's tracked set) or a harness write policy can be added without hardcoding
  names.
- `tests/coverage.ini` owns the coverage data location; local coverage commands and CI use the
  same `tmp/cache/coverage/` path. ADR 0006's tmp kind model and ADR 0013's host port list are
  unchanged; the cache kind's prose now includes probes.

## Revisit when

- a tool needs a write location outside its owner area and `tmp/cache/<tool>/`;
- a root entry beyond the authored skeleton needs a permanent home;
- untracked root files recur in live sessions, so a derived root guard or harness write policy
  is needed;
- a probe needs retention, preview, or cleanup semantics that the cache kind cannot express;
- the read-only rule needs to be stricter than an ephemeral probe under the tool's cache.
