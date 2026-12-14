# Host

The workspace's environment port. Every other tool is built on it.

`host_core.py` imports the Python standard library only. It must not import `lib`,
the kernel, `state`, `memory`, `tmp`, or any future workspace tool.

## Ports

- `fs` — the only text-file port: read, atomic write, existence, listing,
  stat, mkdir, remove.
- `clock` — local ISO time (seconds or microseconds), UTC datetime, local date.
- `env` — generic environment lookup.
- `session` — the session binding from `[host].session_env`.
- `lock` — an advisory cross-process lock extension.

The host never knows an identity, a state kind, a memory entry, or a tmp kind.

## Check

`python tools/tools.py host check` probes every operation and prints one table row per
operation. `base` failures are problems; extension failures are warnings.
The same check is folded into `python tools/tools.py check`; only base failures fail it.
