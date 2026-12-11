"""Memory — fixed engine over discovered kind and source adapters."""

from __future__ import annotations

import importlib.util
import re
import sys
sys.dont_write_bytecode = True
import tomllib
from dataclasses import dataclass
from pathlib import Path

MEMORY_DIR = Path(__file__).resolve().parent
if str(MEMORY_DIR) not in sys.path:
    sys.path.insert(0, str(MEMORY_DIR))

import lib
import memory_entry as entry_mod
import memory_views as views

KINDS_DIR = Path(__file__).resolve().parent / "kinds"
SOURCES_DIR = Path(__file__).resolve().parent / "sources"


@dataclass
class Kind:
    name: str
    tag: str
    order: int
    summary: str
    module: object | None


@dataclass
class Source:
    name: str
    order: int
    when: str
    summary: str
    checks: list[dict]
    module: object | None


def _load_module(name: str, path: Path):
    if not path.exists():
        return None
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise lib.UsageError(f"memory: cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_kinds() -> list[Kind]:
    kinds: dict[str, Kind] = {}
    tags: set[str] = set()
    orders: set[int] = set()
    for manifest in sorted(KINDS_DIR.glob("*/kind.toml")):
        with manifest.open("rb") as handle:
            data = tomllib.load(handle)
        where = f"memory/kinds/{manifest.parent.name}/kind.toml"
        if data.get("schema") != 1:
            raise lib.UsageError(f"{where}: schema must be 1")
        name = data.get("kind")
        if not name or name != manifest.parent.name:
            raise lib.UsageError(f"{where}: kind must match the folder")
        tag = data.get("tag")
        order = data.get("order")
        summary = data.get("summary")
        if not tag or tag in tags:
            raise lib.UsageError(f"{where}: tag is required and unique")
        if not isinstance(order, int) or order in orders:
            raise lib.UsageError(f"{where}: order must be a unique integer")
        if not summary:
            raise lib.UsageError(f"{where}: summary is required")
        module = _load_module(f"memory_kind_{name}", manifest.parent / "adapter.py")
        tags.add(tag)
        orders.add(order)
        kinds[name] = Kind(name=name, tag=tag, order=order, summary=summary, module=module)
    if not kinds:
        raise lib.UsageError("memory: no kind manifests found")
    return sorted(kinds.values(), key=lambda kind: kind.order)


def load_sources() -> list[Source]:
    sources: dict[str, Source] = {}
    orders: set[int] = set()
    for manifest in sorted(SOURCES_DIR.glob("*/source.toml")):
        with manifest.open("rb") as handle:
            data = tomllib.load(handle)
        where = f"memory/sources/{manifest.parent.name}/source.toml"
        if data.get("schema") != 1:
            raise lib.UsageError(f"{where}: schema must be 1")
        name = data.get("source")
        if not name or name != manifest.parent.name:
            raise lib.UsageError(f"{where}: source must match the folder")
        order = data.get("order")
        when = data.get("when")
        summary = data.get("summary")
        if not isinstance(order, int) or order in orders:
            raise lib.UsageError(f"{where}: order must be a unique integer")
        if not when or not summary:
            raise lib.UsageError(f"{where}: when and summary are required")
        checks = data.get("evidence_checks", [])
        for check in checks:
            if not check.get("name") or not check.get("message"):
                raise lib.UsageError(f"{where}: evidence check needs name and message")
            try:
                re.compile(check.get("pattern", ""))
            except re.error as exc:
                raise lib.UsageError(f"{where}: invalid evidence pattern: {exc}") from exc
        module = _load_module(f"memory_source_{name}", manifest.parent / "adapter.py")
        orders.add(order)
        sources[name] = Source(
            name=name,
            order=order,
            when=when,
            summary=summary,
            checks=checks,
            module=module,
        )
    if not sources:
        raise lib.UsageError("memory: no source manifests found")
    return sorted(sources.values(), key=lambda source: source.order)


class Engine:
    def __init__(self, config: dict):
        self.config = config
        self.fs = lib.host().fs
        self.kinds = load_kinds()
        self.sources = {source.name: source for source in load_sources()}
        self.kind_map = {kind.name: kind for kind in self.kinds}
        self.kind_names = [kind.name for kind in self.kinds]
        self.kind_order = {kind.name: kind.order for kind in self.kinds}
        self.area = entry_mod.AREA
        settings = config.get("tools", {}).get("memory", {})
        self.max_bytes = int(settings.get("max_entry_bytes", 0))
        self.review_days = int(settings.get("review_days", 0))

    def entries(self) -> list[dict]:
        return entry_mod.load_all()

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
        if not self.fs.exists(self.area):
            return ["memory: DECL-1 memory is enabled but .agents/memory is missing"]
        if self.max_bytes <= 0 or self.review_days <= 0:
            problems.append("memory: DECL-1 [memory] max_entry_bytes and review_days must be positive")
        if not self.fs.exists(entry_mod.ENTRIES):
            problems.append("memory/entries: PLACE-1 the entries directory is missing")
        if not self.fs.exists(entry_mod.USES):
            problems.append("memory/uses.md: PLACE-1 the citation ledger is missing")
        for path in (entry_mod.INDEX, entry_mod.RETIRED_VIEW):
            if not self.fs.exists(path):
                problems.append(f"memory/{path.name}: GEN-1 the view is missing; run memory index")
        entries, parse_problems = entry_mod.scan_all()
        problems.extend(parse_problems)
        for item in entries:
            problems.extend(entry_mod.problems(item, self, True))
        if self.fs.exists(entry_mod.INDEX):
            if self.fs.read_text(entry_mod.INDEX) != views.render_index(self, entries):
                problems.append("memory/index.md: GEN-1 the view does not match a fresh run")
        if self.fs.exists(entry_mod.RETIRED_VIEW):
            if self.fs.read_text(entry_mod.RETIRED_VIEW) != views.render_retired(self, entries):
                problems.append("memory/retired.md: GEN-1 the view does not match a fresh run")
        problems.extend(views.uses_problems(self, entries))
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
    path = entry_mod.RETIRED_VIEW if retired else entry_mod.INDEX
    fs = lib.host().fs
    if not fs.exists(path):
        raise lib.UsageError(f"memory list: {path.name} is missing; run memory index")
    sys.stdout.write(fs.read_text(path))
    return 0


def cmd_index(ctx, argv: list[str]) -> int:
    if argv:
        raise lib.UsageError("memory index: takes no arguments")
    engine = Engine(ctx.config)
    fs = lib.host().fs
    fs.mkdir(entry_mod.AREA)
    fs.mkdir(entry_mod.ENTRIES)
    if not fs.exists(entry_mod.USES):
        fs.write_text_atomic(entry_mod.USES, views.uses_header())
    engine.write_index()
    print("memory: index written")
    return 0


def cmd_check(ctx, argv: list[str]) -> int:
    all_due = "--all" in argv
    rest = [value for value in argv if value != "--all"]
    if rest:
        raise lib.UsageError("memory check: accepts only --all")
    engine = Engine(ctx.config)
    problems = engine.problems()
    for problem in problems:
        print(problem)
    entries, _ = entry_mod.scan_all()
    print(f"memory: never cited {views.never_cited(entries)} verified entries")
    print(f"memory check: {len(problems)} problem(s)")
    return 1 if problems else 0


def cmd_sources(ctx, argv: list[str]) -> int:
    if argv:
        raise lib.UsageError("memory sources: takes no arguments")
    print(Engine(ctx.config).sources_text())
    return 0


def cmd_search(ctx, argv: list[str]) -> int:
    if not argv:
        raise lib.UsageError("memory search: provide at least one word")
    engine = Engine(ctx.config)
    results = views.search(engine, argv)
    for line in results:
        print(line)
    return 0 if results else 1


def _entry(ctx, name: str) -> tuple[Engine, dict]:
    if not name or name.startswith("--"):
        raise lib.UsageError("memory: an entry name is required")
    engine = Engine(ctx.config)
    return engine, entry_mod.find(name)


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
    session = require_session(ctx)
    engine, item = _entry(ctx, name)
    _guard_status(item, ("verified",), "use")
    if "|" in values["decision"] or "|" in values["evidence"]:
        raise lib.UsageError("memory use: values must not contain a literal pipe")
    views.append_citation(entry_mod.today().isoformat(), name, session, values["decision"], values["evidence"])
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
    entry_mod.set_verified(item, entry_mod.today(), session)
    entry_mod.save(item)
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
    entry_mod.set_verified(item, entry_mod.today(), session)
    entry_mod.save(item)
    write_after(engine)
    print(f"memory: reverified {item['name']}")
    return 0


def cmd_revise(ctx, argv: list[str]) -> int:
    if len(argv) != 1:
        raise lib.UsageError("memory revise: one entry name is required")
    require_session(ctx)
    engine, item = _entry(ctx, argv[0])
    _guard_status(item, ("verified",), "revise")
    if "Former claim:" not in item["body"]:
        raise lib.Refused("memory revise: the body must contain a Former claim line")
    entry_mod.clear_verified(item)
    item["fm"]["status"] = "candidate"
    entry_mod.save(item)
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
    entry_mod.set_retired(item, entry_mod.today(), reason)
    entry_mod.save(item)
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
    entry_mod.save(item)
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


def spec(config: dict) -> dict:
    return {
        "kinds": [
            {
                "kind": kind.name,
                "tag": kind.tag,
                "order": kind.order,
                "summary": kind.summary,
            }
            for kind in load_kinds()
        ],
        "sources": [
            {
                "source": source.name,
                "order": source.order,
                "when": source.when,
                "summary": source.summary,
                "checks": source.checks,
            }
            for source in load_sources()
        ],
    }


def check(ctx) -> list[str]:
    settings = ctx.config.get("tools", {}).get("memory", {})
    if not settings.get("enabled", False):
        return []
    return Engine(ctx.config).problems()
