"""Workspace kernel: discover tools, validate manifests, dispatch commands."""

from __future__ import annotations

import importlib.util
import sys
sys.dont_write_bytecode = True
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import lib  # noqa: E402  (path is prepared above)

@dataclass
class Command:
    path: tuple[str, ...]
    summary: str
    params: list[dict] = field(default_factory=list)
    mutates: bool = False
    requires_session: bool = False
    handler: Callable | None = None


@dataclass
class Tool:
    name: str
    summary: str
    module: object
    commands: dict[tuple[str, ...], Command]
    optional: bool = False


class Context:
    def __init__(self, config: dict, tools: dict[str, Tool], tool_name: str, host=None):
        self.host = host or lib.host(config)
        self.root = self.host.fs.root
        self.config = config
        self.session = self.host.session.id
        self.tools = tools
        self.tool = tool_name

    def check_all(self) -> list[str]:
        problems: list[str] = []
        for name, tool in self.tools.items():
            check = getattr(tool.module, "check", None)
            if check is None:
                continue
            try:
                problems.extend(check(self) or [])
            except lib.WorkspaceError as exc:
                problems.append(f"check: {name}: CHECK-1 {exc}")
            except Exception as exc:  # keep one broken tool from hiding the rest
                problems.append(f"check: {name}: CHECK-2 unexpected failure: {exc}")
        return problems


def load_module(module_name: str, path: Path) -> object:
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise lib.UsageError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def _command_from(raw: dict, handler: Callable, where: str) -> Command:
    path = tuple(raw.get("path", []))
    summary = raw.get("summary", "")
    if not summary:
        raise lib.UsageError(f"{where}: command {' '.join(path)} has no summary")
    params = raw.get("params", [])
    if not isinstance(params, list):
        raise lib.UsageError(f"{where}: params must be a list")
    return Command(
        path=path,
        summary=summary,
        params=params,
        mutates=bool(raw.get("mutates", False)),
        requires_session=bool(raw.get("requires_session", False)),
        handler=handler,
    )


def discover(config: dict) -> dict[str, Tool]:
    tools: dict[str, Tool] = {}
    order_metadata: dict[str, tuple[int | None, bool]] = {}
    base_orders: dict[int, str] = {}
    for manifest_path in sorted(TOOLS_DIR.glob("*/tool.toml")):
        with manifest_path.open("rb") as handle:
            data = tomllib.load(handle)
        where = f"tools/{manifest_path.parent.name}/tool.toml"
        if data.get("schema") != 1:
            raise lib.UsageError(f"{where}: manifest schema must be 1")
        name = data.get("name")
        if not name or name != manifest_path.parent.name:
            raise lib.UsageError(f"{where}: name must match the folder")
        if name in tools:
            raise lib.UsageError(f"{where}: duplicate tool {name!r}")
        optional = bool(data.get("optional", False))
        base_order = data.get("base_order")
        if base_order is not None:
            if isinstance(base_order, bool) or not isinstance(base_order, int) or base_order <= 0:
                raise lib.UsageError(f"{where}: base_order must be a positive integer")
            if optional:
                raise lib.UsageError(f"{where}: base_order is only for required tools")
            if base_order in base_orders:
                raise lib.UsageError(
                    f"{where}: base_order {base_order} is already used by {base_orders[base_order]}"
                )
            base_orders[base_order] = name
        if optional:
            settings = config.get("tools", {}).get(name, {})
            if not settings.get("enabled", False):
                continue
        entry_name = data.get("entry")
        if not entry_name:
            raise lib.UsageError(f"{where}: entry is required")
        entry = manifest_path.parent / entry_name
        if not entry.exists():
            raise lib.UsageError(f"{where}: entry {entry_name} is missing")
        module = load_module(f"ws_tool_{name}", entry)
        commands: dict[tuple[str, ...], Command] = {}
        for raw in data.get("commands", []):
            path = tuple(raw.get("path", []))
            handler = getattr(module, "HANDLERS", {}).get(path)
            if handler is None:
                raise lib.UsageError(f"{where}: no handler for {' '.join(path)}")
            commands[path] = _command_from(raw, handler, where)
        extra = getattr(module, "extra_commands", None)
        if extra is not None:
            for raw in extra():
                path = tuple(raw.get("path", []))
                if path in commands:
                    raise lib.UsageError(f"{where}: duplicate command {' '.join(path)}")
                handler = raw.get("handler")
                if handler is None:
                    raise lib.UsageError(f"{where}: dynamic command {' '.join(path)} has no handler")
                commands[path] = _command_from(raw, handler, where)
        if not commands:
            raise lib.UsageError(f"{where}: a tool needs at least one command")
        tools[name] = Tool(
            name=name,
            summary=data.get("summary", ""),
            module=module,
            commands=commands,
            optional=optional,
        )
        order_metadata[name] = (base_order, optional)
    if not tools:
        raise lib.UsageError("tools: no tool manifests found")
    order = lib.canonical_tool_order(order_metadata)
    return {name: tools[name] for name in order}


def spec(config: dict, tools: dict[str, Tool], only: str | None = None) -> dict:
    result: dict = {"root": lib.root_command(config), "version": lib.display_version(), "tools": []}
    for name, tool in tools.items():
        if only is not None and name != only:
            continue
        entry: dict = {"name": name, "summary": tool.summary, "commands": []}
        for path, command in tool.commands.items():
            entry["commands"].append(
                {
                    "path": list(path),
                    "summary": command.summary,
                    "params": command.params,
                    "mutates": command.mutates,
                    "requires_session": command.requires_session,
                }
            )
        extra_spec = getattr(tool.module, "spec", None)
        if extra_spec is not None:
            entry.update(extra_spec(config))
        result["tools"].append(entry)
    return result


def print_root_help(config: dict, tools: dict[str, Tool]) -> None:
    command = lib.root_command(config)
    session = lib.session_id(config) or "(unavailable — [host].session_env is not set)"
    host = config.get("host", {}).get("name", "(not specialized)")
    print(f"{command} — the {command} root command")
    print(f"root:    {lib.ROOT}")
    print(f"command: {command}")
    print(f"host:    {host}")
    print(f"session: {session}")
    print("")
    print("Commands:")
    for name, tool in tools.items():
        print(f"  {name:<8} {tool.summary}")


def print_tool_help(command: str, tool: Tool) -> None:
    print(f"{command} {tool.name} — {tool.summary}")
    print("")
    print("Commands:")
    for path, cmd in tool.commands.items():
        name = " ".join(path) if path else "(root)"
        print(f"  {name:<20} {cmd.summary}")


def print_command_help(command: str, tool: Tool, path: tuple[str, ...], cmd: Command) -> None:
    print(f"{command} {tool.name} {' '.join(path)} — {cmd.summary}")
    if cmd.params:
        print("")
        print("Params:")
        for param in cmd.params:
            flags = f"--{param['name']}" if param.get("kind") == "flag" else f"<{param['name']}>"
            required = "required" if param.get("required") else "optional"
            print(f"  {flags:<18} {required}")


def dispatch(ctx: Context, tool: Tool, rest: list[str], command: str) -> int:
    best_path: tuple[str, ...] | None = None
    best: Command | None = None
    for path, cmd in tool.commands.items():
        if path == ():
            continue
        if tuple(rest[: len(path)]) == path:
            if best_path is None or len(path) > len(best_path):
                best_path = path
                best = cmd
    if best is None and () in tool.commands:
        best_path = ()
        best = tool.commands[()]
    if best is None or best_path is None:
        raise lib.UsageError(
            f"{command} {tool.name}: unknown command {rest[0] if rest else '(none)'!r}"
        )
    remaining = rest[len(best_path) :]
    if any(item in ("-h", "--help") for item in remaining):
        print_command_help(command, tool, best_path, best)
        return 0
    if best.requires_session and ctx.session:
        lib.ensure_session(ctx.host, ctx.session)
    assert best.handler is not None
    return best.handler(ctx, remaining) or 0


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    command = "workspace"
    try:
        if argv and argv[0] in ("--version", "version"):
            print(f"workspace {lib.display_version()}")
            return 0
        config = lib.load_config()
        command = lib.root_command(config)
        tools = discover(config)
        if not argv or argv[0] in ("-h", "--help"):
            print_root_help(config, tools)
            return 0
        if argv[0] == "spec":
            only = argv[1] if len(argv) > 1 else None
            lib.emit(spec(config, tools, only))
            return 0
        tool_name = argv[0]
        if tool_name not in tools:
            raise lib.UsageError(f"{command}: unknown tool {tool_name!r}; try {command} --help")
        tool = tools[tool_name]
        rest = argv[1:]
        if rest and rest[0] in ("-h", "--help"):
            print_tool_help(command, tool)
            return 0
        ctx = Context(config, tools, tool_name, lib.host(config))
        return dispatch(ctx, tool, rest, command)
    except lib.WorkspaceError as exc:
        print(f"{command}: {exc}", file=sys.stderr)
        return exc.exit_code
    except Exception as exc:  # pragma: no cover - unexpected failures stay visible
        print(f"{command}: internal error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
