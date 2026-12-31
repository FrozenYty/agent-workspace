# Host

The workspace's environment port. Every other tool is built on it.

`host_core.py` imports the Python standard library only. It must not import `lib`,
the kernel, `state`, `memory`, `tmp`, or any future workspace tool.

## Ports

- `fs` — the only text-file port: lenient text read, strict UTF-8 read, atomic write,
  existence, listing, stat, mkdir, remove.
- `clock` — local ISO time (seconds or microseconds), UTC datetime, local date.
- `env` — generic environment lookup.
- `session` — the session binding from `[host].session_env`.
- `lock` — an advisory cross-process lock extension.

`fs.read_text` and `fs.read_text_strict` retry a transient Windows permission/sharing violation
on a regular file for up to two seconds; a directory read fails immediately.
`fs.write_text_atomic` writes a sibling temporary file and replaces the target; a transient
Windows permission/sharing violation during the replace is retried for up to two seconds.

The host never knows an identity, a state kind, a memory entry, or a tmp kind.

## Check

`python tools/tools.py host check` probes every operation and prints one table row per
operation. `base` failures are problems; extension failures are warnings.
The same check is folded into `python tools/tools.py check`; only base failures fail it.

Write probes run inside `tmp/cache/host/`, the host tool's deterministic output directory. The
cache directory may remain empty after a run; the probe directory itself is removed in `finally`.
If removal fails, `host check` reports `fs.cleanup` and leaves the probe under `tmp/cache/host/`;
`python tools/tools.py tmp cache clean host` removes it. The repository root is never used for a
probe. This probe is one of the ephemeral writes a check may perform; state checks also take
their write lock under `tmp/cache/state/` (see the [state README](../state/README.md)), and
enabled identity checks take their write lock under `tmp/cache/identity/` (see the
[identity README](../identity/README.md)). A check
never modifies authored files or workspace records. The location contract is recorded in
[ADR 0034](../../docs/decisions/0034-tool-output-has-one-deterministic-location.md).

## Lifecycle

`host` declares no `startup_order` or `finish_order` and owns no phase step. `host check` is a
diagnostic and setup verification command with an ephemeral probe, not an unconditional
Startup or Finish obligation. See the [Start and finish lifecycle](../../docs/reference/lifecycle.md).
