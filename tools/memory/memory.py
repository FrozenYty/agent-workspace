"""Memory — fixed engine over discovered kind and source adapters."""

from __future__ import annotations

import re
import sys
sys.dont_write_bytecode = True
import tomllib
from dataclasses import dataclass
from pathlib import Path

# Helper imports come from this module's directory; workspace contracts and data are
# always resolved from the caller's root through ctx.
CODE_DIR = Path(__file__).resolve().parent
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

import lib
import memory_entry as entry_mod
import memory_recalls as recalls
import memory_views as views

RESERVED_SECTIONS = ("Prevents", "Former claim", "Evidence", "Related")
KIND_NAME_RE = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")


def _tool_dir(root: Path) -> Path:
    """The memory tool's workspace data directory, resolved from the caller's root."""
    return Path(root) / "tools" / "memory"


@dataclass
class Kind:
    name: str
    order: int
    summary: str
    description: str
    use_when: str
    sections: list[str]
    evidence_sections: list[str]
    module: object | None


@dataclass
class Source:
    name: str
    order: int
    when: str
    summary: str
    description: str
    checks: list[dict]
    module: object | None


def _load_module(name: str, path: Path):
    if not path.exists():
        return None
    return lib.load_code_module(name, path)


def load_protocol(root: Path) -> dict:
    with (_tool_dir(root) / "protocol.toml").open("rb") as handle:
        data = tomllib.load(handle)
    if data.get("schema") != 1 or data.get("surface") != "memory" or data.get("surface_api") != 1:
        raise lib.UsageError("memory/protocol.toml: schema, surface or surface_api is invalid")
    if data.get("protocol") != "memory-entry" or data.get("stm") != "stm.md":
        raise lib.UsageError("memory/protocol.toml: protocol or stm declaration is invalid")
    if data.get("kind_contract") != 1 or data.get("source_contract") != 1:
        raise lib.UsageError("memory/protocol.toml: kind_contract and source_contract must be 1")
    if data.get("initial") != "candidate" or data.get("terminal") != []:
        raise lib.UsageError("memory/protocol.toml: initial or terminal is invalid")
    fields = data.get("fields", [])
    if not isinstance(fields, list) or tuple(field.get("name") for field in fields if isinstance(field, dict)) != entry_mod.FIELDS:
        raise lib.UsageError("memory/protocol.toml: fields must match the memory field set")
    status = next((field for field in fields if field.get("name") == "status"), {})
    if set(status.get("values", [])) != set(entry_mod.STATUSES):
        raise lib.UsageError("memory/protocol.toml: status values must match the lifecycle states")
    states = {state.get("name") for state in data.get("states", []) if isinstance(state, dict)}
    if states != set(entry_mod.STATUSES):
        raise lib.UsageError("memory/protocol.toml: states must match the lifecycle states")
    return data


def load_kinds(root: Path) -> list[Kind]:
    kinds: dict[str, Kind] = {}
    orders: set[int] = set()
    for manifest in sorted((_tool_dir(root) / "kinds").glob("*/kind.toml")):
        with manifest.open("rb") as handle:
            data = tomllib.load(handle)
        where = f"memory/kinds/{manifest.parent.name}/kind.toml"
        if data.get("schema") != 2:
            raise lib.UsageError(f"{where}: schema must be 2")
        if data.get("surface") != "memory" or data.get("surface_api") != 1:
            raise lib.UsageError(f"{where}: surface must be memory with surface_api 1")
        if data.get("kind_contract") != 1:
            raise lib.UsageError(f"{where}: kind_contract must be 1")
        name = data.get("kind")
        if not name or name != manifest.parent.name or not KIND_NAME_RE.match(name):
            raise lib.UsageError(f"{where}: kind must match the folder")
        order = data.get("order")
        summary = data.get("summary")
        description = data.get("description")
        use_when = data.get("use_when")
        if not isinstance(order, int) or order in orders:
            raise lib.UsageError(f"{where}: order must be a unique integer")
        if not summary or not description or not use_when:
            raise lib.UsageError(f"{where}: summary, description and use_when are required")
        sections = data.get("sections")
        evidence_sections = data.get("evidence_sections")
        if not isinstance(sections, list) or not sections:
            raise lib.UsageError(f"{where}: sections must be a non-empty list")
        if len(set(sections)) != len(sections):
            raise lib.UsageError(f"{where}: sections must be unique")
        for section_name in sections:
            if not isinstance(section_name, str) or not section_name.strip():
                raise lib.UsageError(f"{where}: section names must be non-empty strings")
            if section_name in RESERVED_SECTIONS:
                raise lib.UsageError(f"{where}: section {section_name!r} is reserved")
        if not isinstance(evidence_sections, list) or not evidence_sections:
            raise lib.UsageError(f"{where}: evidence_sections must be a non-empty list")
        if len(set(evidence_sections)) != len(evidence_sections):
            raise lib.UsageError(f"{where}: evidence_sections must be unique")
        for section_name in evidence_sections:
            if section_name not in sections:
                raise lib.UsageError(f"{where}: evidence section {section_name!r} is not declared")
        entry = data.get("entry")
        if not entry:
            raise lib.UsageError(f"{where}: entry module is required")
        module_path = manifest.parent / entry
        if not module_path.is_file():
            raise lib.UsageError(f"{where}: entry module {entry!r} is missing")
        if not (manifest.parent / "README.md").is_file():
            raise lib.UsageError(f"{where}: README.md is required")
        module = _load_module(f"memory_kind_{name}", module_path)
        if module is None or not callable(getattr(module, "validate", None)):
            raise lib.UsageError(f"{where}: adapter.py must expose validate(entry, engine)")
        orders.add(order)
        kinds[name] = Kind(
            name=name,
            order=order,
            summary=summary,
            description=description,
            use_when=use_when,
            sections=sections,
            evidence_sections=evidence_sections,
            module=module,
        )
    if not kinds:
        raise lib.UsageError("memory: no kind manifests found")
    return sorted(kinds.values(), key=lambda kind: kind.order)


def load_sources(root: Path) -> list[Source]:
    sources: dict[str, Source] = {}
    orders: set[int] = set()
    for manifest in sorted((_tool_dir(root) / "sources").glob("*/source.toml")):
        with manifest.open("rb") as handle:
            data = tomllib.load(handle)
        where = f"memory/sources/{manifest.parent.name}/source.toml"
        if data.get("schema") != 2:
            raise lib.UsageError(f"{where}: schema must be 2")
        if data.get("surface") != "memory" or data.get("surface_api") != 1:
            raise lib.UsageError(f"{where}: surface must be memory with surface_api 1")
        if data.get("source_contract") != 1:
            raise lib.UsageError(f"{where}: source_contract must be 1")
        name = data.get("source")
        if not name or name != manifest.parent.name:
            raise lib.UsageError(f"{where}: source must match the folder")
        order = data.get("order")
        when = data.get("when")
        summary = data.get("summary")
        description = data.get("description")
        if not isinstance(order, int) or order in orders:
            raise lib.UsageError(f"{where}: order must be a unique integer")
        if not when or not summary or not description:
            raise lib.UsageError(f"{where}: when, summary and description are required")
        checks = data.get("evidence_checks", [])
        if not isinstance(checks, list):
            raise lib.UsageError(f"{where}: evidence_checks must be a list")
        for check in checks:
            if not check.get("name") or not check.get("message"):
                raise lib.UsageError(f"{where}: evidence check needs name and message")
            try:
                re.compile(check.get("pattern", ""))
            except re.error as exc:
                raise lib.UsageError(f"{where}: invalid evidence pattern: {exc}") from exc
        entry = data.get("entry")
        module = None
        if entry:
            module_path = manifest.parent / entry
            if not module_path.is_file():
                raise lib.UsageError(f"{where}: entry module {entry!r} is missing")
            module = _load_module(f"memory_source_{name}", module_path)
            if not callable(getattr(module, "validate", None)):
                raise lib.UsageError(f"{where}: adapter.py must expose validate(entry, engine)")
        orders.add(order)
        sources[name] = Source(
            name=name,
            order=order,
            when=when,
            summary=summary,
            description=description,
            checks=checks,
            module=module,
        )
    if not sources:
        raise lib.UsageError("memory: no source manifests found")
    return sorted(sources.values(), key=lambda source: source.order)


class Engine:
    def __init__(self, ctx):
        self.ctx = ctx
        self.host = ctx.host
        self.root = ctx.root
        self.config = ctx.config
        self.fs = ctx.host.fs
        self.paths = entry_mod.paths(ctx.root)
        self.area = self.paths.area
        self.protocol = load_protocol(ctx.root)
        self.kinds = load_kinds(ctx.root)
        self.sources = {source.name: source for source in load_sources(ctx.root)}
        self.kind_map = {kind.name: kind for kind in self.kinds}
        self.kind_names = [kind.name for kind in self.kinds]
        self.kind_order = {kind.name: kind.order for kind in self.kinds}
        settings = ctx.config.get("tools", {}).get("memory", {})
        self.max_bytes = int(settings.get("max_entry_bytes", 0))
        self.review_days = int(settings.get("review_days", 0))

    def entries(self) -> list[dict]:
        return entry_mod.load_all(self)

    def write_index(self) -> None:
        entries = self.entries()
        views.write_views(self, entries)

    def sources_text(self) -> str:
        lines = ["Which source applies? Choose the first that fits.", ""]
        for index, source in enumerate(sorted(self.sources.values(), key=lambda item: item.order), start=1):
            lines.append(f"{index}. {source.name} — {source.when}")
        return "\n".join(lines)

    def problems(self) -> list[str]:
        problems: list[str] = []
        paths = self.paths
        if not self.fs.exists(self.area):
            return ["memory: DECL-1 memory is enabled but .agents/memory is missing"]
        if self.max_bytes <= 0 or self.review_days <= 0:
            problems.append("memory: DECL-1 [memory] max_entry_bytes and review_days must be positive")
        if not self.fs.exists(paths.entries):
            problems.append("memory/entries: PLACE-1 the entries directory is missing")
        if not self.fs.exists(paths.uses):
            problems.append("memory/uses.md: PLACE-1 the citation ledger is missing")
        for path in (paths.index, paths.retired):
            if not self.fs.exists(path):
                problems.append(f"memory/{path.name}: GEN-1 the view is missing; run memory index")
        entries, parse_problems = entry_mod.scan_all(self)
        problems.extend(parse_problems)
        for item in entries:
            problems.extend(entry_mod.problems(item, self, True))
        if self.fs.exists(paths.index):
            if self.fs.read_text(paths.index) != views.render_index(self, entries):
                problems.append("memory/index.md: GEN-1 the view does not match a fresh run")
        if self.fs.exists(paths.retired):
            if self.fs.read_text(paths.retired) != views.render_retired(self, entries):
                problems.append("memory/retired.md: GEN-1 the view does not match a fresh run")
        problems.extend(views.uses_problems(self, entries))
        problems.extend(recalls.problems(self, entries))
        return problems


def require_session(ctx) -> str:
    if not ctx.session:
        raise lib.UsageError("memory: [host].session_env is not set")
    return ctx.session


def write_after(engine: Engine) -> None:
    engine.write_index()


def cmd_list(ctx, argv: list[str]) -> int:
    retired = "--retired" in argv
    rest = [value for value in argv if value != "--retired"]
    if rest:
        raise lib.UsageError("memory list: accepts only --retired")
    paths = entry_mod.paths(ctx.root)
    path = paths.retired if retired else paths.index
    fs = ctx.host.fs
    if not fs.exists(path):
        raise lib.UsageError(f"memory list: {path.name} is missing; run memory index")
    sys.stdout.write(fs.read_text(path))
    return 0


def cmd_index(ctx, argv: list[str]) -> int:
    if argv:
        raise lib.UsageError("memory index: takes no arguments")
    engine = Engine(ctx)
    fs = engine.fs
    paths = engine.paths
    fs.mkdir(paths.area)
    fs.mkdir(paths.entries)
    if not fs.exists(paths.uses):
        fs.write_text_atomic(paths.uses, views.uses_header())
    engine.write_index()
    print("memory: index written")
    return 0


def cmd_check(ctx, argv: list[str]) -> int:
    all_due = "--all" in argv
    rest = [value for value in argv if value != "--all"]
    if rest:
        raise lib.UsageError("memory check: accepts only --all")
    engine = Engine(ctx)
    problems = engine.problems()
    for problem in problems:
        print(problem)
    entries, _ = entry_mod.scan_all(engine)
    print(f"memory: never cited {views.never_cited(engine, entries)} verified entries")
    if ctx.session:
        pending = recalls.pending(engine, entries, ctx.session)
        if pending:
            print(f"memory: recalled this session without a citation: {len(pending)}")
            for item in pending:
                kinds = views.tags(engine, entry_mod.parse_kinds(item["fm"].get("kinds")))
                print(f"  - {item['name']} [{kinds}]")
    print("unverified this run: HIST-1 uses ledger append-only, HIST-2 entries not deleted or renamed (git history is the evidence)")
    print(f"memory check: {len(problems)} problem(s)")
    return 1 if problems else 0


def cmd_sources(ctx, argv: list[str]) -> int:
    if argv:
        raise lib.UsageError("memory sources: takes no arguments")
    print(Engine(ctx).sources_text())
    return 0


def cmd_search(ctx, argv: list[str]) -> int:
    if not argv or not any(word.strip() for word in argv):
        raise lib.UsageError("memory search: provide at least one word")
    session = require_session(ctx)
    engine = Engine(ctx)
    hits, counts = views.search(engine, argv)
    if not hits:
        print("search: nothing matched — a search that finds nothing is a failed probe, not an empty success")
        return 1
    recalls.record(engine, session, [hit["item"]["name"] for hit in hits], views.cited_by_session(engine, session))
    for hit in hits:
        print(views.render_search_hit(engine, hit, counts))
    return 0


def _entry(ctx, name: str) -> tuple[Engine, dict]:
    if not name or name.startswith("--"):
        raise lib.UsageError("memory: an entry name is required")
    engine = Engine(ctx)
    return engine, entry_mod.find(name, engine)


def _guard_status(item: dict, allowed: tuple[str, ...], command: str) -> None:
    if item["fm"].get("status") not in allowed:
        raise lib.Refused(f"memory {command}: entry is {item['fm'].get('status')!r}")


def _structural(engine: Engine, item: dict) -> None:
    problems = entry_mod.problems(item, engine, False)
    if problems:
        raise lib.UsageError("; ".join(problems))


def cmd_use(ctx, argv: list[str]) -> int:
    if not argv or argv[0].startswith("--"):
        raise lib.UsageError("memory use: an entry name is required")
    name = argv[0]
    values = {}
    index = 1
    while index < len(argv):
        key = argv[index]
        if key not in ("--decision", "--evidence") or index + 1 >= len(argv):
            raise lib.UsageError("memory use: --decision and --evidence are required")
        values[key[2:]] = argv[index + 1]
        index += 2
    if "decision" not in values or "evidence" not in values:
        raise lib.UsageError("memory use: --decision and --evidence are required")
    decision = views.canonical_decision(values["decision"])
    evidence = values["evidence"].strip()
    if not decision or not evidence:
        raise lib.UsageError("memory use: --decision and --evidence must be non-empty")
    if "\n" in evidence or "\r" in evidence:
        raise lib.UsageError("memory use: --evidence must be a single line")
    session = require_session(ctx)
    engine, item = _entry(ctx, name)
    _guard_status(item, ("verified",), "use")
    _structural(engine, item)
    if "|" in decision or "|" in evidence:
        raise lib.UsageError("memory use: values must not contain a literal pipe")
    existing = views.find_citation(engine, name, session, decision)
    if existing is not None:
        raise lib.Refused(
            f"memory use: {name} was already cited for this decision in session {session} on "
            f"{existing['date']}; one citation per (entry, session, decision)"
        )
    views.append_citation(engine, entry_mod.today(engine).isoformat(), name, session, decision, evidence)
    recalls.tick(engine, session, name)
    write_after(engine)
    print(f"memory: cited {name}")
    return 0


def cmd_verify(ctx, argv: list[str]) -> int:
    if len(argv) != 1:
        raise lib.UsageError("memory verify: one entry name is required")
    session = require_session(ctx)
    engine, item = _entry(ctx, argv[0])
    _guard_status(item, ("candidate",), "verify")
    _structural(engine, item)
    entry_mod.set_verified(item, entry_mod.today(engine), session)
    entry_mod.save(item, engine)
    write_after(engine)
    print(f"memory: verified {item['name']}")
    return 0


def cmd_reverify(ctx, argv: list[str]) -> int:
    if len(argv) != 1:
        raise lib.UsageError("memory reverify: one entry name is required")
    session = require_session(ctx)
    engine, item = _entry(ctx, argv[0])
    _guard_status(item, ("verified",), "reverify")
    _structural(engine, item)
    entry_mod.set_verified(item, entry_mod.today(engine), session)
    entry_mod.save(item, engine)
    write_after(engine)
    print(f"memory: reverified {item['name']}")
    return 0


def cmd_revise(ctx, argv: list[str]) -> int:
    if len(argv) != 1:
        raise lib.UsageError("memory revise: one entry name is required")
    require_session(ctx)
    engine, item = _entry(ctx, argv[0])
    _guard_status(item, ("verified",), "revise")
    if entry_mod.former_claim_of(item["body"]) is None:
        raise lib.Refused("memory revise: the body must contain a Former claim line")
    entry_mod.clear_verified(item)
    item["fm"]["status"] = "candidate"
    entry_mod.save(item, engine)
    write_after(engine)
    print(f"memory: revised {item['name']}")
    return 0


def cmd_retire(ctx, argv: list[str]) -> int:
    if not argv or argv[0].startswith("--"):
        raise lib.UsageError("memory retire: an entry name is required")
    name = argv[0]
    reason = None
    if len(argv) >= 3 and argv[1] == "--reason":
        reason = argv[2]
    if not reason:
        raise lib.UsageError("memory retire: --reason is required")
    require_session(ctx)
    engine, item = _entry(ctx, name)
    _guard_status(item, ("candidate", "verified"), "retire")
    entry_mod.set_retired(item, entry_mod.today(engine), reason)
    entry_mod.save(item, engine)
    write_after(engine)
    print(f"memory: retired {item['name']}")
    return 0


def cmd_revive(ctx, argv: list[str]) -> int:
    if len(argv) != 1:
        raise lib.UsageError("memory revive: one entry name is required")
    require_session(ctx)
    engine, item = _entry(ctx, argv[0])
    _guard_status(item, ("retired",), "revive")
    entry_mod.clear_retired(item)
    entry_mod.clear_verified(item)
    item["fm"]["status"] = "candidate"
    entry_mod.save(item, engine)
    write_after(engine)
    print(f"memory: revived {item['name']}")
    return 0


HANDLERS = {
    ("list",): cmd_list,
    ("index",): cmd_index,
    ("check",): cmd_check,
    ("sources",): cmd_sources,
    ("search",): cmd_search,
    ("use",): cmd_use,
    ("verify",): cmd_verify,
    ("reverify",): cmd_reverify,
    ("revise",): cmd_revise,
    ("retire",): cmd_retire,
    ("revive",): cmd_revive,
}


def extra_commands(ctx) -> list[dict]:
    return lib.protocol_commands(_tool_dir(ctx.root) / "protocol.toml", HANDLERS)


def spec(ctx) -> dict:
    protocol = load_protocol(ctx.root)
    return {
        "protocol": {
            "protocol": protocol.get("protocol"),
            "surface": protocol.get("surface"),
            "stm": protocol.get("stm"),
            "kind_contract": protocol.get("kind_contract"),
            "source_contract": protocol.get("source_contract"),
            "states": [state.get("name") for state in protocol.get("states", [])],
            "initial": protocol.get("initial"),
            "terminal": protocol.get("terminal", []),
        },
        "kinds": [
            {
                "kind": kind.name,
                "order": kind.order,
                "summary": kind.summary,
                "description": kind.description,
                "use_when": kind.use_when,
                "sections": kind.sections,
                "evidence_sections": kind.evidence_sections,
            }
            for kind in load_kinds(ctx.root)
        ],
        "sources": [
            {
                "source": source.name,
                "order": source.order,
                "when": source.when,
                "summary": source.summary,
                "description": source.description,
                "checks": source.checks,
            }
            for source in load_sources(ctx.root)
        ],
    }


def check(ctx) -> list[str]:
    settings = ctx.config.get("tools", {}).get("memory", {})
    if not settings.get("enabled", False):
        return []
    return Engine(ctx).problems()
