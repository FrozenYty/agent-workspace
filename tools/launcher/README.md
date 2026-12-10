# launcher — command templates

This directory is not a tool. It has no `tool.toml`, no entry module and no
commands, and the kernel never discovers it. It holds the two launcher templates
used when a specialized workspace installs its `workspace` command.

## Templates

```text
command.cmd.tmpl    Windows cmd wrapper
command.sh.tmpl     POSIX sh wrapper
```

Both set the same environment before running the kernel:

```text
PYTHONUTF8=1
PYTHONDONTWRITEBYTECODE=1
```

The first keeps output and source encoding stable; the second is the launcher's
part of the no-bytecode rule. The wrappers then run:

```text
{{ROOT}}/tools/tools.py "$@"     # sh
{{ROOT}}\tools\tools.py %*       # cmd
```

`{{ROOT}}` is the absolute path of the workspace repository. It is replaced when
the launcher is installed; it is not a runtime substitution.

## Status

The templates exist; installing them for a specialized instance is still on the
roadmap. The specialization procedure will copy the right template to the
chosen command path, replace `{{ROOT}}`, and verify that the resulting command
resolves `workspace --help` and `workspace check` from the workspace root.

## Boundaries

- Not a place for Python modules or shared helpers; those live in `tools/lib.py`
  and the owning tool.
- Not a place for generated commands; the command tree comes from each
  `tool.toml` through the kernel.
- Not a host adapter; the wrapper only sets the two environment values and
  delegates to the kernel.
