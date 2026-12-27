"""Workspace kernel: discover tools, validate manifests, dispatch commands.

The kernel is bound to one workspace root. A ``Kernel`` is created for a process/test
invocation; ``Context`` is the per-command view passed to handlers and checks. No
workspace path, host, config or tool registry is a module-level global.
"""

from __future__ import annotations

import os
import sys
sys.dont_write_bytecode = True
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Mapping

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))
HOST_DIR = TOOLS_DIR / "host"
if str(HOST_DIR) not in sys.path:
    sys.path.insert(0, str(HOST_DIR))

import lib  # noqa: E402  (path is prepared above)
import host_core as host_module  # noqa: E402


@dataclass
class Command:
    path: tuple[str, ...]
    summary: str
    params: list[dict] = field(default_factory=list)
    mutates: bool = False
    requires_session: bool = False
    startup_order: int | None = None
    finish_order: int | None = None
    handler: Callable | None = None


@dataclass
class Tool:
    name: str
    summary: str
    module: object
    commands: dict[tuple[str, ...], Command]
    optional: bool = False


@dataclass(frozen=True)
class StartupStep:
    """A kernel-owned startup view step, ordered with tool-declared steps."""

    order: int
    command: tuple[str, ...]
    summary: str
    owner: str


KERNEL_STARTUP_STEPS = (
    StartupStep(
        order=40,
        command=("spec",),
        summary="Show enabled commands for this instance.",
        owner="tools/README.md#start",
    ),
)
KERNEL_FINISH_STEPS: tuple[StartupStep, ...] = ()


class Context:
    """One command invocation against a root-bound Kernel."""

    def __init__(self, kernel: "Kernel", config: dict, tools: dict[str, "Tool"], tool_name: str):
        self.kernel = kernel
        self.root = kernel.root
        self.config = config
        self.host = kernel.make_host(config)
        self.session = self.host.session.id
        self.tools = tools
        self.tool = tool_name

    def path(self, *parts: str) -> Path:
        return self.kernel.path(*parts)

    def now_stamp(self) -> str:
        return self.host.clock.now_local()

    def now_utc(self):
        return self.host.clock.now_utc()

    def new_id(
        self,
        prefix: str,
        length: int,
        entries: Path,
        reserved: set[str] | None = None,
    ) -> str:
        return lib.new_id(
            prefix,
            length,
            entries,
            reserved,
            now=self.host.clock.now_utc(),
        )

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
    return lib.load_code_module(module_name, path)


def _command_label(path: tuple[str, ...]) -> str:
    return " ".join(path) or "(root)"


def _phase_order(
    raw: dict,
    where: str,
    path: tuple[str, ...],
    *,
    field: str,
    allow_mutation: bool,
) -> int | None:
    if field not in raw:
        return None
    value = raw[field]
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise lib.UsageError(f"{where}: {field} must be a positive integer")
    params = raw.get("params", [])
    if isinstance(params, list) and any(
        isinstance(param, dict) and param.get("required") for param in params
    ):
        raise lib.UsageError(
            f"{where}: {field} command {_command_label(path)} must not have required params"
        )
    if bool(raw.get("requires_session", False)):
        raise lib.UsageError(
            f"{where}: {field} command {_command_label(path)} must not require a session"
        )
    if not allow_mutation and bool(raw.get("mutates", False)):
        raise lib.UsageError(
            f"{where}: {field} command {_command_label(path)} must not mutate"
        )
    return value


def _command_from(
    raw: dict,
    handler: Callable,
    where: str,
    *,
    allow_phase_orders: bool = True,
    optional: bool = False,
) -> Command:
    path = tuple(raw.get("path", []))
    summary = raw.get("summary", "")
    if not summary:
        raise lib.UsageError(f"{where}: command {' '.join(path)} has no summary")
    params = raw.get("params", [])
    if not isinstance(params, list):
        raise lib.UsageError(f"{where}: params must be a list")
    if not allow_phase_orders:
        for field in ("startup_order", "finish_order"):
            if field in raw:
                raise lib.UsageError(
                    f"{where}: {field} is only allowed on manifest commands"
                )
    startup_order = (
        _phase_order(
            raw,
            where,
            path,
            field="startup_order",
            allow_mutation=not optional,
        )
        if allow_phase_orders
        else None
    )
    finish_order = (
        _phase_order(
            raw,
            where,
            path,
            field="finish_order",
            allow_mutation=False,
        )
        if allow_phase_orders
        else None
    )
    return Command(
        path=path,
        summary=summary,
        params=params,
        mutates=bool(raw.get("mutates", False)),
        requires_session=bool(raw.get("requires_session", False)),
        startup_order=startup_order,
        finish_order=finish_order,
        handler=handler,
    )


class Kernel:
    """A root-bound workspace kernel.

    ``root`` is resolved and supplied by the adapter: the production CLI entry derives it
    from the checkout, tests supply a temporary copy. ``env`` is the invocation
    environment snapshot (defaults to the current process environment).
    """

    def __init__(self, root: Path, env: Mapping[str, str] | None = None):
        self.root = Path(root).resolve()
        self.env = dict(os.environ if env is None else env)

    @classmethod
    def from_entry(cls, entry_file: str | Path) -> "Kernel":
        return cls(Path(entry_file).resolve().parents[1])

    def path(self, *parts: str) -> Path:
        return self.root.joinpath(*parts)

    def make_host(self, config: dict) -> host_module.Host:
        return host_module.Host(self.root, config.get("host", {}), env=self.env)

    def load_config(self) -> dict:
        with (self.root / "config.toml").open("rb") as handle:
            return tomllib.load(handle)

    def discover(self, ctx: Context) -> dict[str, Tool]:
        tools: dict[str, Tool] = {}
        order_metadata: dict[str, tuple[int | None, bool]] = {}
        base_orders: dict[int, str] = {}
        startup_orders: dict[int, str] = {
            step.order: f"kernel {_command_label(step.command)}" for step in KERNEL_STARTUP_STEPS
        }
        finish_orders: dict[int, str] = {
            step.order: f"kernel {_command_label(step.command)}" for step in KERNEL_FINISH_STEPS
        }
        for manifest_path in sorted((self.root / "tools").glob("*/tool.toml")):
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
            seen_paths: set[tuple[str, ...]] = set()
            for raw in data.get("commands", []):
                if not isinstance(raw, dict):
                    continue
                path = tuple(raw.get("path", []))
                if path in seen_paths:
                    raise lib.UsageError(f"{where}: duplicate command {_command_label(path)}")
                seen_paths.add(path)
                for field, orders in (
                    ("startup_order", startup_orders),
                    ("finish_order", finish_orders),
                ):
                    value = _phase_order(
                        raw,
                        where,
                        path,
                        field=field,
                        allow_mutation=(not optional if field == "startup_order" else False),
                    )
                    if value is None:
                        continue
                    if value in orders:
                        raise lib.UsageError(
                            f"{where}: {field} {value} is already used by {orders[value]}"
                        )
                    orders[value] = f"{where} {_command_label(path)}"
            if optional:
                settings = ctx.config.get("tools", {}).get(name, {})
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
                if path in commands:
                    raise lib.UsageError(f"{where}: duplicate command {_command_label(path)}")
                handler = getattr(module, "HANDLERS", {}).get(path)
                if handler is None:
                    raise lib.UsageError(f"{where}: no handler for {' '.join(path)}")
                commands[path] = _command_from(raw, handler, where, optional=optional)
            extra = getattr(module, "extra_commands", None)
            if extra is not None:
                for raw in extra(ctx):
                    path = tuple(raw.get("path", []))
                    if path in commands:
                        raise lib.UsageError(f"{where}: duplicate command {' '.join(path)}")
                    handler = raw.get("handler")
                    if handler is None:
                        raise lib.UsageError(f"{where}: dynamic command {' '.join(path)} has no handler")
                    commands[path] = _command_from(
                        raw, handler, where, allow_phase_orders=False
                    )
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

    def startup_steps(self, ctx: Context, tools: dict[str, Tool]) -> list[dict]:
        steps = [
            {
                "order": step.order,
                "command": list(step.command),
                "summary": step.summary,
                "owner": step.owner,
            }
            for step in KERNEL_STARTUP_STEPS
        ]
        for name, tool in tools.items():
            for path, command in tool.commands.items():
                if command.startup_order is None:
                    continue
                steps.append(
                    {
                        "order": command.startup_order,
                        "command": [name, *path],
                        "summary": command.summary,
                        "owner": f"tools/{name}/README.md#start",
                    }
                )
        return sorted(steps, key=lambda step: step["order"])

    def print_startup(self, ctx: Context, tools: dict[str, Tool]) -> None:
        print("startup — run these steps in ascending order")
        for step in self.startup_steps(ctx, tools):
            print("")
            print(f" {step['order']:>3}  python tools/tools.py {' '.join(step['command'])}")
            print(f"      {step['summary']}")
            print(f"      owner: {step['owner']}")

    def finish_steps(self, ctx: Context, tools: dict[str, Tool]) -> list[dict]:
        steps = [
            {
                "order": step.order,
                "command": list(step.command),
                "summary": step.summary,
                "owner": step.owner,
            }
            for step in KERNEL_FINISH_STEPS
        ]
        for name, tool in tools.items():
            for path, command in tool.commands.items():
                if command.finish_order is None:
                    continue
                steps.append(
                    {
                        "order": command.finish_order,
                        "command": [name, *path],
                        "summary": command.summary,
                        "owner": f"tools/{name}/README.md#finish",
                    }
                )
        return sorted(steps, key=lambda step: step["order"])

    def print_finish(self, ctx: Context, tools: dict[str, Tool]) -> None:
        print("finish — run these steps in ascending order")
        for step in self.finish_steps(ctx, tools):
            print("")
            print(f" {step['order']:>3}  python tools/tools.py {' '.join(step['command'])}")
            print(f"      {step['summary']}")
            print(f"      owner: {step['owner']}")

    def spec(self, ctx: Context, tools: dict[str, Tool], only: str | None = None) -> dict:
        result: dict = {
            "root": lib.root_command(ctx.config),
            "version": lib.root_version(self.root / "VERSION"),
            "tools": [],
        }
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
                entry.update(extra_spec(ctx))
            result["tools"].append(entry)
        return result

    def print_root_help(self, ctx: Context, tools: dict[str, Tool]) -> None:
        command = lib.root_command(ctx.config)
        session = ctx.host.session.id or "(unavailable — [host].session_env is not set)"
        host = ctx.config.get("host", {}).get("name", "(not specialized)")
        print(f"{command} — the {command} root command")
        print(f"root:    {self.root}")
        print(f"command: {command}")
        print(f"host:    {host}")
        print(f"session: {session}")
        print("")
        print("Commands:")
        for name, tool in tools.items():
            print(f"  {name:<8} {tool.summary}")

    def run(self, argv: list[str] | None = None) -> int:
        argv = list(sys.argv[1:] if argv is None else argv)
        command = "workspace"
        try:
            if argv and argv[0] in ("--version", "version"):
                print(f"workspace {lib.root_version(self.root / 'VERSION')}")
                return 0
            config = self.load_config()
            command = lib.root_command(config)
            ctx = Context(self, config, {}, "")
            tools = self.discover(ctx)
            ctx.tools = tools
            if not argv or argv[0] in ("-h", "--help"):
                self.print_root_help(ctx, tools)
                return 0
            if argv[0] == "spec":
                only = argv[1] if len(argv) > 1 else None
                lib.emit(self.spec(ctx, tools, only))
                return 0
            if argv[0] == "startup":
                if len(argv) > 1:
                    raise lib.UsageError("startup: takes no arguments")
                self.print_startup(ctx, tools)
                return 0
            if argv[0] == "finish":
                if len(argv) > 1:
                    raise lib.UsageError("finish: takes no arguments")
                self.print_finish(ctx, tools)
                return 0
            tool_name = argv[0]
            if tool_name not in tools:
                raise lib.UsageError(
                    f"unknown tool {tool_name!r}; try `python tools/tools.py --help`"
                )
            tool = tools[tool_name]
            rest = argv[1:]
            if rest and rest[0] in ("-h", "--help"):
                print_tool_help(command, tool)
                return 0
            ctx.tool = tool_name
            return dispatch(ctx, tool, rest, command)
        except host_module.HostUnavailable as exc:
            print(f"{command}: {exc}", file=sys.stderr)
            return 2
        except lib.WorkspaceError as exc:
            print(f"{command}: {exc}", file=sys.stderr)
            return exc.exit_code
        except Exception as exc:  # pragma: no cover - unexpected failures stay visible
            print(f"{command}: internal error: {exc}", file=sys.stderr)
            return 2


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
            f"{tool.name}: unknown command {rest[0] if rest else '(none)'!r}"
        )
    remaining = rest[len(best_path) :]
    if any(item in ("-h", "--help") for item in remaining):
        print_command_help(command, tool, best_path, best)
        return 0
    if best.requires_session and ctx.session:
        lib.ensure_session(ctx.host, ctx.session)
    assert best.handler is not None
    return best.handler(ctx, remaining) or 0
