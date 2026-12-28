"""The state engine: fixed commands, discovered protocols, generated views, checks."""

from __future__ import annotations

import contextlib
import sys
sys.dont_write_bytecode = True
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

WRITE_LOCK_TIMEOUT = 5.0

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import lib  # noqa: E402
import host_core  # noqa: E402
import eventlog  # noqa: E402


@dataclass
class Protocol:
    name: str
    prefix: str
    summary: str
    description: str
    surface: str
    surface_api: int
    entry: str
    depends: list[str]
    initial: str
    terminal: list[str]
    status_field: str
    terminal_time: str | None
    event_log: str | None
    states: list[dict]
    requires_tool: str | None
    fields: list[dict]
    sections: list[dict]
    commands: list[dict]
    publishes: list[dict]
    subscribes: list[str]
    module: object


def _load_module(module_name: str, path: Path) -> object:
    return lib.load_code_module(module_name, path)


def load_protocols(ctx) -> list[Protocol]:
    config = ctx.config
    registered = lib.prefix_registry(config)
    length = int(config.get("ids", {}).get("prefix_length", 3))
    protocols: dict[str, Protocol] = {}
    for manifest in sorted(ctx.path("tools", "state", "protocols").glob("*/protocol.toml")):
        with manifest.open("rb") as handle:
            data = tomllib.load(handle)
        where = f"protocols/{manifest.parent.name}/protocol.toml"
        if data.get("schema") != 1:
            raise lib.UsageError(f"{where}: manifest schema must be 1")
        name = data.get("protocol")
        if not name or name != manifest.parent.name:
            raise lib.UsageError(f"{where}: name must match the folder")
        if name in protocols:
            raise lib.UsageError(f"{where}: duplicate protocol {name!r}")
        surface = data.get("surface", "")
        if surface != "state":
            raise lib.UsageError(f"{where}: surface must be state")
        if data.get("surface_api") != 1:
            raise lib.UsageError(f"{where}: surface_api must be 1")
        prefix = data.get("prefix", "")
        if len(prefix) != length or not prefix.isalnum() or prefix.upper() != prefix:
            raise lib.UsageError(f"{where}: prefix must be {length} uppercase letters or digits")
        if registered.get(prefix) is None:
            raise lib.UsageError(f"{where}: prefix {prefix} is not registered in config.toml")
        fields = list(data.get("fields", []))
        status_field = data.get("status_field")
        if status_field is None or not any(field.get("name") == status_field for field in fields):
            raise lib.UsageError(f"{where}: status_field must name a declared field")
        terminal = list(data.get("terminal", []))
        states = list(data.get("states", []))
        state_names = [state.get("name") for state in states]
        initial = data.get("initial")
        if initial not in state_names:
            raise lib.UsageError(f"{where}: initial must be one of the declared states")
        if not terminal or any(value not in state_names for value in terminal):
            raise lib.UsageError(f"{where}: terminal must name declared states")
        if initial in terminal:
            raise lib.UsageError(f"{where}: the initial state cannot be terminal")
        terminal_time = data.get("terminal_time")
        field_types = {field.get("name"): field.get("type") for field in fields if isinstance(field, dict)}
        if terminal:
            if not isinstance(terminal_time, str) or terminal_time not in field_types:
                raise lib.UsageError(f"{where}: terminal states need a declared terminal_time field")
            if field_types[terminal_time] != "timestamp":
                raise lib.UsageError(f"{where}: terminal_time must name a timestamp field")
        elif terminal_time is not None:
            raise lib.UsageError(f"{where}: terminal_time belongs only to a protocol with terminal states")
        event_log = data.get("event_log")
        if event_log is not None and (not isinstance(event_log, str) or not event_log.strip()):
            raise lib.UsageError(f"{where}: event_log must name a generated section")
        requires_tool = data.get("requires_tool")
        if requires_tool:
            tool = config.get("tools", {}).get(requires_tool, {})
            if not tool.get("enabled", False):
                continue
        entry_name = data.get("entry")
        if not entry_name:
            raise lib.UsageError(f"{where}: entry is required")
        module_path = manifest.parent / entry_name
        if not module_path.exists():
            raise lib.UsageError(f"{where}: module {entry_name} is missing")
        stm_path = manifest.parent / "stm.md"
        if not stm_path.exists():
            raise lib.UsageError(f"{where}: stm.md is missing")
        stm_text = stm_path.read_text(encoding="utf-8")
        if f"# matrix: {name}" not in stm_text:
            raise lib.UsageError(f"{where}: stm.md must start its matrix as '# matrix: {name}'")
        _validate_stm(where, name, stm_text, states, initial, terminal)
        module = _load_module(f"ws_protocol_{name}", module_path)
        for required in ("load", "view", "problems", "handle"):
            if not hasattr(module, required):
                raise lib.UsageError(f"{where}: module needs {required}()")
        if event_log is not None:
            verbs = getattr(module, "EVENT_VERBS", None)
            if not isinstance(verbs, (tuple, list)) or not verbs:
                raise lib.UsageError(f"{where}: event_log module needs a non-empty EVENT_VERBS")
            if not callable(getattr(module, "replay", None)):
                raise lib.UsageError(f"{where}: event_log module needs replay()")
        protocols[name] = Protocol(
            name=name,
            prefix=prefix,
            summary=data.get("summary", ""),
            description=data.get("description", ""),
            surface=surface,
            surface_api=1,
            entry=entry_name,
            depends=list(data.get("depends", [])),
            initial=initial,
            terminal=terminal,
            status_field=status_field,
            terminal_time=terminal_time,
            event_log=event_log,
            states=states,
            requires_tool=requires_tool,
            fields=fields,
            sections=list(data.get("sections", [])),
            commands=list(data.get("commands", [])),
            publishes=list(data.get("publishes", [])),
            subscribes=list(data.get("subscribes", [])),
            module=module,
        )
    for protocol in protocols.values():
        for dependency in protocol.depends:
            if dependency not in protocols:
                raise lib.UsageError(f"protocol {protocol.name}: unknown dependency {dependency!r}")
    return _ordered(protocols)


def _validate_stm(where: str, name: str, text: str, states: list[dict], initial: str, terminal: list[str]) -> None:
    rows: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("| state \\ event"):
            continue
        if stripped.startswith("|---"):
            continue
        if stripped.startswith("| ") and stripped.endswith(" |"):
            rows.append(stripped)
    declared = {state.get("name") for state in states}
    found: set[str] = set()
    initial_label = False
    terminal_labels: set[str] = set()
    for row in rows:
        first = row.strip("|").split("|", 1)[0].strip()
        label = first
        if "(initial)" in label:
            initial_label = True
            label = label.replace("(initial)", "").strip()
        if "(terminal)" in label:
            terminal_labels.add(label.replace("(terminal)", "").strip())
            label = label.replace("(terminal)", "").strip()
        found.add(label)
    if found != declared:
        raise lib.UsageError(f"{where}: stm.md states {sorted(found)} do not match manifest states {sorted(declared)}")
    if not initial_label or initial not in found:
        raise lib.UsageError(f"{where}: stm.md must label the initial state {initial!r}")
    if set(terminal) != terminal_labels:
        raise lib.UsageError(f"{where}: stm.md terminal states {sorted(terminal_labels)} do not match {sorted(terminal)}")


def _ordered(protocols: dict[str, Protocol]) -> list[Protocol]:
    ordered: list[Protocol] = []
    done: set[str] = set()
    visiting: set[str] = set()

    def visit(name: str) -> None:
        if name in done:
            return
        if name in visiting:
            raise lib.UsageError(f"protocol: dependency cycle at {name!r}")
        visiting.add(name)
        for dependency in protocols[name].depends:
            visit(dependency)
        visiting.remove(name)
        done.add(name)
        ordered.append(protocols[name])

    for name in sorted(protocols):
        visit(name)
    return ordered


def read_ledger(host) -> dict[str, str]:
    return lib.read_session_ledger(host)


class Engine:
    def __init__(self, ctx):
        self.ctx = ctx
        self.root = ctx.root
        self.host = ctx.host
        self.config = ctx.config
        self.protocols = load_protocols(ctx)
        self._protocol = {protocol.name: protocol for protocol in self.protocols}

    @property
    def entries(self) -> Path:
        return self.ctx.path(".agents", "state", "entries")

    @property
    def current(self) -> Path:
        return self.ctx.path(".agents", "state", "current.md")

    @property
    def history(self) -> Path:
        return self.ctx.path(".agents", "state", "history.md")

    @property
    def session(self) -> str | None:
        return self.ctx.session

    def new_id(self, prefix: str) -> str:
        return self.ctx.new_id(prefix, int(self.config["ids"]["prefix_length"]), self.entries)

    def now_stamp(self) -> str:
        return self.ctx.now_stamp()

    def require_session(self) -> str:
        session = self.ctx.session
        if not session:
            raise lib.UsageError("session: [host].session_env is not set")
        return session

    def protocol(self, name: str) -> Protocol:
        if name not in self._protocol:
            raise lib.UsageError(f"state: unknown protocol {name!r}")
        return self._protocol[name]

    def ledger(self) -> dict[str, str]:
        return read_ledger(self.host)

    def scan_records(self) -> tuple[list[dict], list[str]]:
        if not self.host.fs.exists(self.entries):
            return [], []
        records: list[dict] = []
        problems: list[str] = []
        for path in sorted(self.host.fs.list_dir(self.entries)):
            if path.suffix != ".md":
                continue
            try:
                fields, body = lib.parse_markdown(self.host.fs.read_text(path))
                protocol_name = fields.get("protocol")
                if protocol_name not in self._protocol:
                    problems.append(f"{path.name}: PARSE-1 unknown protocol {protocol_name!r}")
                    continue
                record = self._protocol[protocol_name].module.load(path, fields, body)
                records.append(record)
            except lib.WorkspaceError as exc:
                problems.append(f"{path.name}: PARSE-1 {exc}")
        return records, problems

    def records(self) -> list[dict]:
        records, problems = self.scan_records()
        if problems:
            raise lib.UsageError(problems[0])
        return records

    def records_of(self, protocol_name: str) -> list[dict]:
        return [record for record in self.records() if record["fm"]["protocol"] == protocol_name]

    def find(self, protocol_name: str, value: str) -> dict:
        for record in self.records_of(protocol_name):
            if record["fm"].get("id") == value:
                return record
        raise lib.UsageError(f"state {protocol_name}: no record {value!r}")

    def save(self, record: dict) -> None:
        record["body"] = record["body"].rstrip() + "\n"
        record["h1"] = lib.first_h1(record["body"])
        record["sections"] = lib.sections(record["body"])
        self.host.fs.write_text_atomic(record["path"], lib.render_markdown(record["fm"], record["body"]))

    def publish(self, event: dict) -> None:
        for protocol in self.protocols:
            apply = getattr(protocol.module, "apply", None)
            if apply is not None:
                apply(self, event)

    def _history_days(self) -> int:
        value = self.config.get("tools", {}).get("state", {}).get("history_days", 30)
        try:
            days = int(value)
        except (TypeError, ValueError):
            return 30
        return days if days > 0 else 30

    def _in_history(self, record: dict, protocol: Protocol) -> bool:
        status = record["fm"].get(protocol.status_field)
        if status not in protocol.terminal:
            return False
        if not protocol.terminal_time:
            return False
        raw = record["fm"].get(protocol.terminal_time)
        if not raw:
            return False
        try:
            resolved = lib.parse_stamp(str(raw)).astimezone().date()
        except lib.UsageError:
            return False
        age = (self.host.clock.today() - resolved).days
        return 0 <= age < self._history_days()

    def render_view(self, view: str, records: list[dict], window: bool = True) -> str:
        sections: set[str] = set()
        for protocol in self.protocols:
            for section in protocol.sections:
                if section.get("view") == view:
                    sections.add(section["title"])
        ordered_sections = sorted(sections, key=lambda title: (title.casefold(), title))
        section_rank = {title: index for index, title in enumerate(ordered_sections)}
        lines_by_section: dict[str, list[dict]] = {title: [] for title in ordered_sections}
        count_entries: list[tuple[int, str, int]] = []
        shown = 0
        for protocol in self.protocols:
            relevant = [record for record in records if record["fm"]["protocol"] == protocol.name]
            visible = relevant
            if view == "history" and window:
                visible = [record for record in relevant if self._in_history(record, protocol)]
            for line in protocol.module.view(self, visible, view, self.now_stamp()) or []:
                if line["section"] in lines_by_section:
                    lines_by_section[line["section"]].append(line)
                    shown += 1
            counter = getattr(protocol.module, "count", None)
            if counter is not None:
                protocol_sections = [section for section in protocol.sections if section.get("view") == view]
                if protocol_sections:
                    label = protocol_sections[0].get("counts") or protocol_sections[0]["title"]
                    count_entries.append(
                        (section_rank[protocol_sections[0]["title"]], label, counter(self, relevant, view))
                    )
        counts = [(label, count) for _rank, label, count in sorted(count_entries)]
        out = [
            f"# {view.capitalize()}",
            f"Generated by `{lib.root_command(self.config)} state fold` at "
            f"{self.now_stamp()}; do not edit.",
        ]
        if view == "history":
            total = sum(count for _label, count in counts)
            if window:
                out.extend(
                    [
                        f"Window: resolved in the last {self._history_days()} days.",
                        f"{shown} shown; {total} terminal records total.",
                    ]
                )
            else:
                out.append("All terminal records.")
        out.append("")
        for title in ordered_sections:
            lines = sorted(lines_by_section[title], key=lambda item: item.get("order", ()))
            if not lines:
                continue
            out.append(f"## {title}")
            time_header = "Time" if view == "current" else "Resolved"
            out.append(f"| Status | ID | Title | {time_header} |")
            out.append("|---|---|---|---|")
            out.extend(
                lib.table_row(
                    line["status"],
                    f"`{line['id']}`",
                    line["title"],
                    line["time"],
                )
                for line in lines
            )
            out.append("")
        if counts:
            out.append("## Counts")
            out.extend(lib.count_lines(counts))
        return "\n".join(out).rstrip() + "\n"

    def fold(self) -> None:
        records = self.records()
        self.host.fs.write_text_atomic(self.current, self.render_view("current", records))
        self.host.fs.write_text_atomic(self.history, self.render_view("history", records))

    def problems(self) -> list[str]:
        problems: list[str] = []
        for protocol in self.protocols:
            check_config = getattr(protocol.module, "config_problems", None)
            if callable(check_config):
                problems.extend(check_config(self))
        records, parse_problems = self.scan_records()
        problems.extend(parse_problems)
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
            protocol = self._protocol.get(fields.get("protocol"))
            if protocol is None:
                problems.append(f"{path.name}: DECL-2 protocol is not registered")
                continue
            if not value.startswith(protocol.prefix):
                problems.append(f"{path.name}: ID-1 ID does not start with {protocol.prefix}")
            if lib.first_h1(record["body"]) is None:
                problems.append(f"{path.name}: SHAPE-3 the first content line must be an H1")
            if not lib.is_english(record["body"]):
                problems.append(f"{path.name}: LANG-1 the record is not English")
            for field_spec in protocol.fields:
                field_name = field_spec["name"]
                if field_spec.get("required") and fields.get(field_name) is None:
                    problems.append(f"{path.name}: SHAPE-2 missing field {field_name}")
                if field_spec.get("type") == "enum" and fields.get(field_name) is not None:
                    values = field_spec.get("values", [])
                    if fields[field_name] not in values:
                        problems.append(f"{path.name}: SHAPE-2 {field_name} is not in {values}")
            for field_spec in protocol.fields:
                if field_spec.get("type") == "session" and fields.get(field_spec["name"]):
                    if fields[field_spec["name"]] not in ledger:
                        problems.append(f"{path.name}: REF-1 unknown session {fields[field_spec['name']]}")
            for field_spec in protocol.fields:
                name = field_spec["name"]
                if field_spec.get("type") == "timestamp" and fields.get(name) is not None:
                    try:
                        lib.parse_stamp(str(fields[name]))
                    except lib.UsageError:
                        problems.append(f"{path.name}: SHAPE-2 {name} is not a timestamp")
            if protocol.terminal_time:
                status = fields.get(protocol.status_field)
                raw = fields.get(protocol.terminal_time)
                if status in protocol.terminal:
                    if not raw:
                        problems.append(f"{path.name}: SHAPE-2 a terminal record needs {protocol.terminal_time}")
                elif raw is not None:
                    problems.append(f"{path.name}: SHAPE-2 a non-terminal record cannot have {protocol.terminal_time}")
            if protocol.event_log:
                problems.extend(eventlog.check(self, record, protocol))
            problems.extend(protocol.module.problems(self, record))
        for view, path in (("current", self.current), ("history", self.history)):
            if not self.host.fs.exists(path):
                problems.append(f"{path.name}: GEN-2 the view is missing; run `state fold`")
                continue
            expected = self.render_view(view, records)
            actual = self.host.fs.read_text(path)
            expected_lines = [line for line in expected.splitlines() if not line.startswith("Generated by `")]
            actual_lines = [line for line in actual.splitlines() if not line.startswith("Generated by `")]
            if expected_lines != actual_lines:
                problems.append(f"{path.name}: GEN-2 the view does not match a fresh fold")
        return problems


def _command_for(protocol: Protocol, verb: str) -> dict:
    for command in protocol.commands:
        if command.get("name") == verb:
            return command
    raise lib.UsageError(f"state {protocol.name}: no command {verb!r}")


def run_protocol(ctx, protocol_name: str, verb: str, argv: list[str]) -> int:
    engine = Engine(ctx)
    protocol = engine.protocol(protocol_name)
    command = _command_for(protocol, verb)
    if command.get("requires_session"):
        engine.require_session()

    def execute() -> None:
        events = protocol.module.handle(engine, verb, argv) or []
        for event in events:
            engine.publish(event)
        if command.get("mutates"):
            engine.fold()

    if command.get("mutates"):
        with _write_lock(engine):
            execute()
    else:
        execute()
    return 0


@contextlib.contextmanager
def _write_lock(engine):
    lock = engine.ctx.path("tmp", "cache", "state", "state.lock")
    try:
        with engine.host.lock.exclusive(lock, timeout=WRITE_LOCK_TIMEOUT):
            yield
    except host_core.HostUnavailable as exc:
        raise lib.WorkspaceError(f"state: write lock unavailable: {exc}") from exc


def cmd_read(ctx, argv: list[str]) -> int:
    all_records = "--all" in argv
    values = [value for value in argv if value != "--all"]
    if len(values) > 1:
        raise lib.UsageError("state read: view must be current or history")
    view = values[0] if values else "current"
    if view not in ("current", "history"):
        raise lib.UsageError("state read: view must be current or history")
    if all_records and view != "history":
        raise lib.UsageError("state read: --all applies to history")
    engine = Engine(ctx)
    with _write_lock(engine):
        if all_records:
            sys.stdout.write(engine.render_view("history", engine.records(), window=False))
            return 0
        path = engine.current if view == "current" else engine.history
        if not ctx.host.fs.exists(path):
            raise lib.UsageError(f"state read: {path.name} does not exist; run `state fold`")
        sys.stdout.write(ctx.host.fs.read_text(path))
    return 0


def cmd_fold(ctx, argv: list[str]) -> int:
    if argv:
        raise lib.UsageError("state fold: takes no arguments")
    engine = Engine(ctx)
    with _write_lock(engine):
        engine.fold()
    return 0


def cmd_check(ctx, argv: list[str]) -> int:
    if argv:
        raise lib.UsageError("state check: takes no arguments")
    engine = Engine(ctx)
    with _write_lock(engine):
        problems = engine.problems()
    for problem in problems:
        print(problem)
    print("unverified this run: HIST-1 append-only, HIST-2 no deletion, HIST-3 no renaming (git history is the evidence)")
    print(f"state check: {len(problems)} problem(s)")
    return 1 if problems else 0


HANDLERS = {
    ("read",): cmd_read,
    ("fold",): cmd_fold,
    ("check",): cmd_check,
}


def extra_commands(ctx) -> list[dict]:
    protocols = load_protocols(ctx)
    commands: list[dict] = []
    for protocol in protocols:
        for command in protocol.commands:
            verb = command["name"]
            commands.append(
                {
                    "path": (protocol.name, verb),
                    "summary": command.get("summary", ""),
                    "params": command.get("params", []),
                    "mutates": bool(command.get("mutates", False)),
                    "requires_session": bool(command.get("requires_session", False)),
                    "handler": (lambda ctx, argv, k=protocol.name, v=verb: run_protocol(ctx, k, v, argv)),
                }
            )
    return commands


def spec(ctx) -> dict:
    protocols = load_protocols(ctx)
    return {
        "protocols": [
            {
                "protocol": protocol.name,
                "prefix": protocol.prefix,
                "surface": protocol.surface,
                "surface_api": protocol.surface_api,
                "initial": protocol.initial,
                "terminal": protocol.terminal,
                "status_field": protocol.status_field,
                "terminal_time": protocol.terminal_time,
                "event_log": protocol.event_log,
                "states": protocol.states,
                "summary": protocol.summary,
                "depends": protocol.depends,
                "fields": protocol.fields,
                "sections": protocol.sections,
                "commands": protocol.commands,
                "publishes": protocol.publishes,
                "subscribes": protocol.subscribes,
            }
            for protocol in protocols
        ]
    }


def check(ctx) -> list[str]:
    engine = Engine(ctx)
    with _write_lock(engine):
        return engine.problems()
