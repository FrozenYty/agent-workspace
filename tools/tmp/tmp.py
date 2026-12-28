"""tmp — fixed engine over discovered scratch kinds."""

from __future__ import annotations

import re
import shutil
import sys
sys.dont_write_bytecode = True
import tomllib
from dataclasses import dataclass
from pathlib import Path

import lib

CLEAN_MODES = {"entry", "key", "key-or-all", "all"}


def _kinds_dir(ctx) -> Path:
    return ctx.root / "tools" / "tmp" / "kinds"


@dataclass
class Kind:
    name: str
    command: str
    directory: str
    order: int
    summary: str
    identity: str
    id_prefix: str | None
    note: bool
    indexed: bool
    clean: str
    commands: list[dict]
    module: object


def _load_module(name: str, path: Path) -> object:
    return lib.load_code_module(f"tmp_kind_{name}", path)


def load_kinds(ctx) -> list[Kind]:
    config = ctx.config
    registered = lib.prefix_registry(config)
    length = int(config.get("ids", {}).get("prefix_length", 3))
    kinds: dict[str, Kind] = {}
    commands: set[str] = set()
    directories: set[str] = set()
    orders: set[int] = set()
    for manifest in sorted(_kinds_dir(ctx).glob("*/kind.toml")):
        with manifest.open("rb") as handle:
            data = tomllib.load(handle)
        where = f"tmp/kinds/{manifest.parent.name}/kind.toml"
        if data.get("schema") != 1:
            raise lib.UsageError(f"{where}: schema must be 1")
        name = data.get("kind")
        if not name or name != manifest.parent.name or not re.fullmatch(r"[a-z][a-z0-9-]*", name):
            raise lib.UsageError(f"{where}: kind must match the folder and be lowercase")
        command = data.get("command")
        if not command or not re.fullmatch(r"[a-z][a-z0-9-]*", command):
            raise lib.UsageError(f"{where}: command must be lowercase")
        directory = data.get("directory")
        if not directory or "/" in directory or directory in ("index.md",):
            raise lib.UsageError(f"{where}: directory must be one level under tmp")
        order = data.get("order")
        if not isinstance(order, int) or order < 0:
            raise lib.UsageError(f"{where}: order must be a non-negative integer")
        summary = data.get("summary")
        if not summary:
            raise lib.UsageError(f"{where}: summary is required")
        identity = data.get("identity")
        if identity not in ("id", "key"):
            raise lib.UsageError(f"{where}: identity must be id or key")
        id_prefix = data.get("id_prefix")
        if identity == "id":
            if not id_prefix or not re.fullmatch(r"[A-Z0-9]{3}", id_prefix):
                raise lib.UsageError(f"{where}: id_prefix must be three uppercase characters")
            if registered.get(id_prefix) != name:
                raise lib.UsageError(f"{where}: id_prefix {id_prefix} is not registered for {name}")
        elif id_prefix:
            raise lib.UsageError(f"{where}: identity=key cannot carry id_prefix")
        note = bool(data.get("note"))
        indexed = bool(data.get("index"))
        if indexed and (identity != "id" or not note):
            raise lib.UsageError(f"{where}: index=true requires identity=id and note=true")
        clean = data.get("clean")
        if clean not in CLEAN_MODES:
            raise lib.UsageError(f"{where}: clean must be one of {sorted(CLEAN_MODES)}")
        command_specs = data.get("commands", [])
        if not command_specs:
            raise lib.UsageError(f"{where}: a kind needs at least one command")
        verb_names: set[str] = set()
        for spec in command_specs:
            for field in ("startup_order", "finish_order"):
                if field in spec:
                    raise lib.UsageError(
                        f"{where}: {field} is only allowed on tool.toml commands"
                    )
            verb = spec.get("name")
            if not verb or not re.fullmatch(r"[a-z][a-z0-9-]*", verb):
                raise lib.UsageError(f"{where}: command names must be lowercase")
            if verb in verb_names:
                raise lib.UsageError(f"{where}: duplicate command {verb}")
            verb_names.add(verb)
            if not spec.get("summary"):
                raise lib.UsageError(f"{where}: command {verb} needs a summary")
            if not isinstance(spec.get("mutates"), bool):
                raise lib.UsageError(f"{where}: command {verb} needs mutates")
            params = spec.get("params", [])
            if not isinstance(params, list):
                raise lib.UsageError(f"{where}: command {verb} params must be a list")
            for param in params:
                if param.get("kind") not in ("value", "flag"):
                    raise lib.UsageError(f"{where}: command {verb} param kind must be value or flag")
                if not param.get("name"):
                    raise lib.UsageError(f"{where}: command {verb} param needs a name")
        module_path = manifest.parent / f"{name}.py"
        if not module_path.exists():
            raise lib.UsageError(f"{where}: module {name}.py is missing")
        module = _load_module(name, module_path)
        for required in ("scan", "view", "index_rows", "problems", "handle"):
            if not hasattr(module, required):
                raise lib.UsageError(f"{where}: module needs {required}()")
        if name in kinds:
            raise lib.UsageError(f"{where}: duplicate kind {name}")
        if command in commands:
            raise lib.UsageError(f"{where}: duplicate command namespace {command}")
        if directory in directories:
            raise lib.UsageError(f"{where}: duplicate directory {directory}")
        if order in orders:
            raise lib.UsageError(f"{where}: duplicate order {order}")
        commands.add(command)
        directories.add(directory)
        orders.add(order)
        kinds[name] = Kind(
            name=name,
            command=command,
            directory=directory,
            order=order,
            summary=summary,
            identity=identity,
            id_prefix=id_prefix,
            note=note,
            indexed=indexed,
            clean=clean,
            commands=command_specs,
            module=module,
        )
    if not kinds:
        raise lib.UsageError("tmp: no kind manifests found")
    return sorted(kinds.values(), key=lambda kind: kind.order)


class Engine:
    def __init__(self, ctx):
        self.ctx = ctx
        self.config = ctx.config
        self.host = ctx.host
        self.fs = ctx.host.fs
        self.kinds = load_kinds(ctx)
        self.root = ctx.root / "tmp"
        self._kind = {kind.name: kind for kind in self.kinds}

    def kind(self, name: str) -> Kind:
        if name not in self._kind:
            raise lib.UsageError(f"tmp: unknown kind {name!r}")
        return self._kind[name]

    def kind_dir(self, kind: Kind) -> Path:
        return self.root / kind.directory

    def new_id(self, prefix: str, length: int, entries: Path) -> str:
        return self.ctx.new_id(prefix, length, entries)

    def list_text(self) -> str:
        lines: list[str] = []
        for kind in self.kinds:
            lines.append(kind.name.capitalize())
            view = kind.module.view(self) or []
            lines.extend(view if view else ["  (none)"])
        return "\n".join(lines)

    def index_rows(self) -> list[dict]:
        rows: list[dict] = []
        for kind in self.kinds:
            if not kind.indexed:
                continue
            part = kind.module.index_rows(self) or []
            rows.extend(sorted(part, key=lambda row: row["id"], reverse=True))
        return rows

    def index_text(self) -> str:
        lines = [
            "# tmp index",
            "Generated by `workspace tmp index`; do not edit.",
            "",
        ]
        rows = self.index_rows()
        if not rows:
            lines.append("- none yet")
        else:
            lines.extend(["| ID | Kind | Created | Title |", "|---|---|---|---|"])
            for row in rows:
                lines.append(
                    lib.table_row(f"`{row['id']}`", row["kind"], row["created"], row["title"])
                )
        return "\n".join(lines) + "\n"

    def write_index(self) -> None:
        self.fs.mkdir(self.root)
        self.fs.write_text_atomic(self.root / "index.md", self.index_text())

    def problems(self) -> list[str]:
        if not self.fs.exists(self.root):
            return []
        problems: list[str] = []
        allowed = {"index.md"} | {kind.directory for kind in self.kinds}
        for child in sorted(self.fs.list_dir(self.root)):
            if child.name not in allowed:
                problems.append(
                    f"tmp/{child.name}: PLACE-1 unknown entry; use `tmp scratch new` for scratch "
                    "or put tool output under tmp/cache/<tool>/; see tools/tmp/README.md"
                )
        rows = self.index_rows()
        index = self.root / "index.md"
        if rows and not self.fs.exists(index):
            problems.append("tmp/index.md: GEN-1 the index is missing; run `tmp index`")
        if self.fs.exists(index):
            actual = self.fs.read_text(index)
            if actual != self.index_text():
                problems.append("tmp/index.md: GEN-1 the index does not match a fresh run")
        for kind in self.kinds:
            problems.extend(kind.module.problems(self))
        return problems


def dump(ctx, argv: list[str]) -> int:
    if argv:
        raise lib.UsageError("tmp list: takes no arguments")
    print(Engine(ctx).list_text())
    return 0


def cmd_index(ctx, argv: list[str]) -> int:
    if argv:
        raise lib.UsageError("tmp index: takes no arguments")
    Engine(ctx).write_index()
    print("tmp: index written")
    return 0


def cmd_check(ctx, argv: list[str]) -> int:
    if argv:
        raise lib.UsageError("tmp check: takes no arguments")
    problems = Engine(ctx).problems()
    for problem in problems:
        print(problem)
    print(f"tmp check: {len(problems)} problem(s)")
    return 1 if problems else 0


def run_kind(ctx, kind_name: str, verb: str, argv: list[str]) -> int:
    engine = Engine(ctx)
    kind = engine.kind(kind_name)
    command = next((item for item in kind.commands if item["name"] == verb), None)
    if command is None:
        raise lib.UsageError(f"tmp {kind.command}: unknown command {verb!r}")
    kind.module.handle(engine, verb, argv)
    if command.get("mutates") and kind.indexed:
        engine.write_index()
    return 0


HANDLERS = {
    ("list",): dump,
    ("index",): cmd_index,
    ("check",): cmd_check,
}


def extra_commands(ctx) -> list[dict]:
    commands: list[dict] = []
    for kind in load_kinds(ctx):
        for command in kind.commands:
            verb = command["name"]
            commands.append(
                {
                    "path": (kind.command, verb),
                    "summary": command["summary"],
                    "params": command.get("params", []),
                    "mutates": command["mutates"],
                    "requires_session": False,
                    "handler": (lambda ctx, argv, k=kind.name, v=verb: run_kind(ctx, k, v, argv)),
                }
            )
    return commands


def spec(ctx) -> dict:
    return {
        "kinds": [
            {
                "kind": kind.name,
                "command": kind.command,
                "directory": kind.directory,
                "order": kind.order,
                "identity": kind.identity,
                "id_prefix": kind.id_prefix,
                "note": kind.note,
                "index": kind.indexed,
                "clean": kind.clean,
                "commands": kind.commands,
            }
            for kind in load_kinds(ctx)
        ]
    }


def check(ctx) -> list[str]:
    return Engine(ctx).problems()
