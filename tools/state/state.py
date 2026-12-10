"""The state engine: fixed commands, discovered kinds, generated views, checks."""

from __future__ import annotations

import importlib.util
import sys
sys.dont_write_bytecode = True
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

STATE_DIR = Path(__file__).resolve().parents[2] / ".agents" / "state"
ENTRIES = STATE_DIR / "entries"
SESSIONS = STATE_DIR / "sessions.md"
CURRENT = STATE_DIR / "current.md"
HISTORY = STATE_DIR / "history.md"
KINDS_DIR = Path(__file__).resolve().parent / "kinds"

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import lib  # noqa: E402


@dataclass
class Kind:
    name: str
    prefix: str
    summary: str
    description: str
    depends: list[str]
    fields: list[dict]
    sections: list[dict]
    commands: list[dict]
    publishes: list[dict]
    subscribes: list[str]
    module: object


def _load_module(module_name: str, path: Path) -> object:
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise lib.UsageError(f"kind: cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def load_kinds(config: dict) -> list[Kind]:
    registered = config.get("ids", {}).get("prefixes", {})
    length = int(config.get("ids", {}).get("prefix_length", 3))
    kinds: dict[str, Kind] = {}
    for manifest in sorted(KINDS_DIR.glob("*/kind.toml")):
        with manifest.open("rb") as handle:
            data = tomllib.load(handle)
        where = f"kinds/{manifest.parent.name}/kind.toml"
        if data.get("schema") != 1:
            raise lib.UsageError(f"{where}: manifest schema must be 1")
        name = data.get("kind")
        if not name or name != manifest.parent.name:
            raise lib.UsageError(f"{where}: name must match the folder")
        if name in kinds:
            raise lib.UsageError(f"{where}: duplicate kind {name!r}")
        prefix = data.get("prefix", "")
        if len(prefix) != length or not prefix.isalnum() or prefix.upper() != prefix:
            raise lib.UsageError(f"{where}: prefix must be {length} uppercase letters or digits")
        if registered.get(prefix) is None:
            raise lib.UsageError(f"{where}: prefix {prefix} is not registered in config.toml")
        module_path = manifest.parent / f"{name}.py"
        if not module_path.exists():
            raise lib.UsageError(f"{where}: module {name}.py is missing")
        module = _load_module(f"ws_kind_{name}", module_path)
        for required in ("load", "view", "problems", "handle"):
            if not hasattr(module, required):
                raise lib.UsageError(f"{where}: module needs {required}()")
        kinds[name] = Kind(
            name=name,
            prefix=prefix,
            summary=data.get("summary", ""),
            description=data.get("description", ""),
            depends=list(data.get("depends", [])),
            fields=list(data.get("fields", [])),
            sections=list(data.get("sections", [])),
            commands=list(data.get("commands", [])),
            publishes=list(data.get("publishes", [])),
            subscribes=list(data.get("subscribes", [])),
            module=module,
        )
    for kind in kinds.values():
        for dependency in kind.depends:
            if dependency not in kinds:
                raise lib.UsageError(f"kind {kind.name}: unknown dependency {dependency!r}")
    return _ordered(kinds)


def _ordered(kinds: dict[str, Kind]) -> list[Kind]:
    ordered: list[Kind] = []
    done: set[str] = set()
    visiting: set[str] = set()

    def visit(name: str) -> None:
        if name in done:
            return
        if name in visiting:
            raise lib.UsageError(f"kind: dependency cycle at {name!r}")
        visiting.add(name)
        for dependency in kinds[name].depends:
            visit(dependency)
        visiting.remove(name)
        done.add(name)
        ordered.append(kinds[name])

    for name in sorted(kinds):
        visit(name)
    return ordered


def read_ledger(host) -> dict[str, str]:
    rows: dict[str, str] = {}
    if not host.fs.exists(SESSIONS):
        return rows
    text = host.fs.read_text(SESSIONS)
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("| `"):
            continue
        parts = [part.strip() for part in line.strip("|").split("|")]
        if len(parts) < 2:
            continue
        rows[parts[0].strip("`")] = parts[1]
    return rows


def write_ledger(host, rows: dict[str, str]) -> None:
    lines = [
        "# Sessions",
        "Append-only: one row per session, written on its first state command.",
        "",
        "| session | first_seen |",
        "|---|---|",
    ]
    for session in sorted(rows):
        lines.append(f"| `{session}` | {rows[session]} |")
    host.fs.write_text_atomic(SESSIONS, "\n".join(lines) + "\n")


class Engine:
    def __init__(self, ctx):
        self.ctx = ctx
        self.host = ctx.host
        self.config = ctx.config
        self.kinds = load_kinds(self.config)
        self._kind = {kind.name: kind for kind in self.kinds}

    @property
    def session(self) -> str | None:
        return self.ctx.session

    def require_session(self) -> str:
        session = self.ctx.session
        if not session:
            raise lib.UsageError("session: [host].session_env is not set")
        rows = read_ledger(self.host)
        if session not in rows:
            rows[session] = self.host.clock.now_local()
            write_ledger(self.host, rows)
        return session

    def kind(self, name: str) -> Kind:
        if name not in self._kind:
            raise lib.UsageError(f"state: unknown kind {name!r}")
        return self._kind[name]

    def ledger(self) -> dict[str, str]:
        return read_ledger(self.host)

    def records(self) -> list[dict]:
        if not self.host.fs.exists(ENTRIES):
            return []
        records: list[dict] = []
        for path in sorted(self.host.fs.list_dir(ENTRIES)):
            if path.suffix != ".md":
                continue
            fields, body = lib.parse_markdown(self.host.fs.read_text(path))
            kind_name = fields.get("kind")
            if kind_name not in self._kind:
                raise lib.UsageError(f"{path.name}: unknown kind {kind_name!r}")
            record = self._kind[kind_name].module.load(path, fields, body)
            records.append(record)
        return records

    def records_of(self, kind_name: str) -> list[dict]:
        return [record for record in self.records() if record["fm"]["kind"] == kind_name]

    def find(self, kind_name: str, value: str) -> dict:
        for record in self.records_of(kind_name):
            if record["fm"].get("id") == value:
                return record
        raise lib.UsageError(f"state {kind_name}: no record {value!r}")

    def save(self, record: dict) -> None:
        record["body"] = record["body"].rstrip() + "\n"
        record["h1"] = lib.first_h1(record["body"])
        record["sections"] = lib.sections(record["body"])
        self.host.fs.write_text_atomic(record["path"], lib.render_markdown(record["fm"], record["body"]))

    def publish(self, event: dict) -> None:
        for kind in self.kinds:
            apply = getattr(kind.module, "apply", None)
            if apply is not None:
                apply(self, event)

    def render_view(self, view: str, records: list[dict]) -> str:
        sections: dict[str, int] = {}
        for kind in self.kinds:
            for section in kind.sections:
                if section.get("view") == view:
                    sections[section["title"]] = int(section.get("order", 0))
        ordered_sections = sorted(sections, key=lambda title: (sections[title], title))
        lines_by_section: dict[str, list[dict]] = {title: [] for title in ordered_sections}
        counts: list[tuple[str, int]] = []
        for kind in self.kinds:
            relevant = [record for record in records if record["fm"]["kind"] == kind.name]
            for line in kind.module.view(self, relevant, view, self.host.clock.now_local()) or []:
                if line["section"] in lines_by_section:
                    lines_by_section[line["section"]].append(line)
            counter = getattr(kind.module, "count", None)
            if counter is not None:
                kind_sections = [section for section in kind.sections if section.get("view") == view]
                if kind_sections:
                    label = kind_sections[0].get("counts") or kind_sections[0]["title"]
                    counts.append((label, counter(self, relevant, view)))
        out = [
            f"# {view.capitalize()}",
            f"Generated by `{lib.root_command(self.config)} state fold` at {self.host.clock.now_local()}; do not edit.",
            "",
        ]
        for title in ordered_sections:
            lines = sorted(lines_by_section[title], key=lambda item: item.get("order", ()))
            if not lines:
                continue
            out.append(f"## {title}")
            out.extend(line["text"] for line in lines)
            out.append("")
        if counts:
            out.append("## Counts")
            out.append(" · ".join(f"{label} {count}" for label, count in counts))
        return "\n".join(out).rstrip() + "\n"

    def fold(self) -> None:
        records = self.records()
        self.host.fs.write_text_atomic(CURRENT, self.render_view("current", records))
        self.host.fs.write_text_atomic(HISTORY, self.render_view("history", records))

    def problems(self) -> list[str]:
        problems: list[str] = []
        records = self.records()
        ledger = read_ledger(self.host)
        seen_ids: set[str] = set()
        for record in records:
            path = record["path"]
            fields = record["fm"]
            value = fields.get("id")
            if not value:
                problems.append(f"{path.name}: ID-1 record has no id")
                continue
            if path.stem != value:
                problems.append(f"{path.name}: ID-1 filename does not equal the ID")
            if value in seen_ids:
                problems.append(f"{path.name}: ID-2 duplicate ID {value}")
            seen_ids.add(value)
            kind = self._kind.get(fields.get("kind"))
            if kind is None:
                problems.append(f"{path.name}: DECL-2 kind is not registered")
                continue
            if not value.startswith(kind.prefix):
                problems.append(f"{path.name}: ID-1 ID does not start with {kind.prefix}")
            if lib.first_h1(record["body"]) is None:
                problems.append(f"{path.name}: SHAPE-3 the first content line must be an H1")
            if not lib.is_english(record["body"]):
                problems.append(f"{path.name}: LANG-1 the record is not English")
            for field_spec in kind.fields:
                field_name = field_spec["name"]
                if field_spec.get("required") and fields.get(field_name) is None:
                    problems.append(f"{path.name}: SHAPE-2 missing field {field_name}")
                if field_spec.get("type") == "enum" and fields.get(field_name) is not None:
                    values = field_spec.get("values", [])
                    if fields[field_name] not in values:
                        problems.append(f"{path.name}: SHAPE-2 {field_name} is not in {values}")
            for field_spec in kind.fields:
                if field_spec.get("type") == "session" and fields.get(field_spec["name"]):
                    if fields[field_spec["name"]] not in ledger:
                        problems.append(f"{path.name}: REF-1 unknown session {fields[field_spec['name']]}")
            problems.extend(kind.module.problems(self, record))
        if not self.host.fs.exists(SESSIONS):
            problems.append("sessions.md: the ledger is missing")
        else:
            if not lib.is_english(self.host.fs.read_text(SESSIONS)):
                problems.append("sessions.md: LANG-1 the ledger is not English")
        for view, path in (("current", CURRENT), ("history", HISTORY)):
            if not self.host.fs.exists(path):
                problems.append(f"{path.name}: GEN-2 the view is missing; run state fold")
                continue
            expected = self.render_view(view, records)
            actual = self.host.fs.read_text(path)
            expected_lines = [line for line in expected.splitlines() if not line.startswith("Generated by `")]
            actual_lines = [line for line in actual.splitlines() if not line.startswith("Generated by `")]
            if expected_lines != actual_lines:
                problems.append(f"{path.name}: GEN-2 the view does not match a fresh fold")
        return problems


def _command_for(kind: Kind, verb: str) -> dict:
    for command in kind.commands:
        if command.get("name") == verb:
            return command
    raise lib.UsageError(f"state {kind.name}: no command {verb!r}")


def run_kind(ctx, kind_name: str, verb: str, argv: list[str]) -> int:
    engine = Engine(ctx)
    kind = engine.kind(kind_name)
    command = _command_for(kind, verb)
    if command.get("requires_session"):
        engine.require_session()
    events = kind.module.handle(engine, verb, argv) or []
    for event in events:
        engine.publish(event)
    if command.get("mutates"):
        engine.fold()
    return 0


def cmd_read(ctx, argv: list[str]) -> int:
    view = argv[0] if argv else "current"
    if view not in ("current", "history"):
        raise lib.UsageError("state read: view must be current or history")
    path = CURRENT if view == "current" else HISTORY
    if not ctx.host.fs.exists(path):
        raise lib.UsageError(f"state read: {path.name} does not exist; run state fold")
    sys.stdout.write(ctx.host.fs.read_text(path))
    return 0


def cmd_fold(ctx, argv: list[str]) -> int:
    if argv:
        raise lib.UsageError("state fold: takes no arguments")
    Engine(ctx).fold()
    return 0


def cmd_sessions(ctx, argv: list[str]) -> int:
    if argv:
        raise lib.UsageError("state sessions: takes no arguments")
    if not ctx.host.fs.exists(SESSIONS):
        raise lib.UsageError("state sessions: the ledger is missing")
    sys.stdout.write(ctx.host.fs.read_text(SESSIONS))
    return 0


def cmd_check(ctx, argv: list[str]) -> int:
    if argv:
        raise lib.UsageError("state check: takes no arguments")
    problems = Engine(ctx).problems()
    for problem in problems:
        print(problem)
    print("unverified this run: HIST-1 append-only, HIST-2 no deletion, HIST-3 no renaming (git history is the evidence)")
    return 1 if problems else 0


HANDLERS = {
    ("read",): cmd_read,
    ("fold",): cmd_fold,
    ("check",): cmd_check,
    ("sessions",): cmd_sessions,
}


def extra_commands() -> list[dict]:
    config = lib.load_config()
    kinds = load_kinds(config)
    commands: list[dict] = []
    for kind in kinds:
        for command in kind.commands:
            verb = command["name"]
            commands.append(
                {
                    "path": (kind.name, verb),
                    "summary": command.get("summary", ""),
                    "params": command.get("params", []),
                    "mutates": bool(command.get("mutates", False)),
                    "requires_session": bool(command.get("requires_session", False)),
                    "handler": (lambda ctx, argv, k=kind.name, v=verb: run_kind(ctx, k, v, argv)),
                }
            )
    return commands


def spec(config: dict) -> dict:
    kinds = load_kinds(config)
    return {
        "kinds": [
            {
                "kind": kind.name,
                "prefix": kind.prefix,
                "summary": kind.summary,
                "depends": kind.depends,
                "fields": kind.fields,
                "sections": kind.sections,
                "commands": kind.commands,
                "publishes": kind.publishes,
                "subscribes": kind.subscribes,
            }
            for kind in kinds
        ]
    }


def check(ctx) -> list[str]:
    return Engine(ctx).problems()
