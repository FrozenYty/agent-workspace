"""Identity kind manifests and persona cards."""

from __future__ import annotations

import sys
sys.dont_write_bytecode = True
import tomllib
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import lib

from identity_common import FILL, ID_RE, entries_dir, kinds_dir


@dataclass(frozen=True)
class Section:
    name: str
    type: str
    required: bool
    summary: str


@dataclass(frozen=True)
class Kind:
    name: str
    prefix: str
    summary: str
    gloss: bool
    sections: list[Section]


SECTION_TYPES = ("paragraph", "bullets", "recipient-bullets")


def load_kinds(ctx) -> list[Kind]:
    registered = lib.prefix_registry(ctx.config)
    kinds: list[Kind] = []
    for manifest in sorted(kinds_dir(ctx).glob("*/kind.toml")):
        with manifest.open("rb") as handle:
            data = tomllib.load(handle)
        where = f"identity/kinds/{manifest.parent.name}/kind.toml"
        if data.get("schema") != 1:
            raise lib.UsageError(f"{where}: schema must be 1")
        name = data.get("kind")
        if not name or name != manifest.parent.name:
            raise lib.UsageError(f"{where}: kind must match the folder")
        prefix = data.get("prefix")
        if not prefix or len(prefix) != int(ctx.config["ids"]["prefix_length"]):
            raise lib.UsageError(f"{where}: prefix must match prefix_length")
        if registered.get(prefix) != name:
            raise lib.UsageError(f"{where}: prefix {prefix} is not registered for {name}")
        raw_sections = data.get("sections")
        if not isinstance(raw_sections, list) or not raw_sections:
            raise lib.UsageError(f"{where}: sections must be a non-empty list")
        sections: list[Section] = []
        names: set[str] = set()
        for entry in raw_sections:
            section_name = entry.get("name")
            section_type = entry.get("type")
            if not section_name or section_name in names:
                raise lib.UsageError(f"{where}: section names must be non-empty and unique")
            if section_type not in SECTION_TYPES:
                raise lib.UsageError(f"{where}: section {section_name} has an unknown type")
            if not entry.get("summary"):
                raise lib.UsageError(f"{where}: section {section_name} needs a summary")
            names.add(section_name)
            sections.append(
                Section(
                    name=section_name,
                    type=section_type,
                    required=bool(entry.get("required", True)),
                    summary=entry["summary"],
                )
            )
        if not data.get("summary"):
            raise lib.UsageError(f"{where}: summary is required")
        kinds.append(
            Kind(
                name=name,
                prefix=prefix,
                summary=data["summary"],
                gloss=bool(data.get("gloss", False)),
                sections=sections,
            )
        )
    if not kinds:
        raise lib.UsageError("identity: no kinds found")
    return kinds


def kind(ctx, name: str = "persona") -> Kind:
    for item in load_kinds(ctx):
        if item.name == name:
            return item
    raise lib.UsageError(f"identity: no kind {name!r}")


def card_text(display: str, schema: Kind) -> str:
    lines = ["---", f"kind: {schema.name}", "---", "", f"# {display}", ""]
    for section in schema.sections:
        lines.append(f"## {section.name}")
        marker = f"<!-- fill: {section.summary} -->"
        if section.type in ("bullets", "recipient-bullets"):
            lines.append(f"- {marker}")
        else:
            lines.append(marker)
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def parse_card(ctx, path: Path) -> dict:
    fields, body = lib.parse_markdown(ctx.host.fs.read_text(path))
    return {
        "path": path,
        "name": path.stem,
        "fm": fields,
        "body": body,
        "h1": lib.first_h1(body) or "",
        "sections": lib.sections(body),
    }


def scan_cards(ctx) -> tuple[list[dict], list[str]]:
    fs = ctx.host.fs
    entries = entries_dir(ctx)
    if not fs.exists(entries):
        return [], []
    cards: list[dict] = []
    problems: list[str] = []
    for path in sorted(fs.list_dir(entries)):
        if path.suffix != ".md":
            continue
        if not ID_RE.match(path.stem):
            problems.append(f"{path.name}: PLACE-1 identity cards must use a PER ID as the filename")
            continue
        try:
            cards.append(parse_card(ctx, path))
        except lib.WorkspaceError as exc:
            problems.append(f"{path.name}: PARSE-1 {exc}")
    return cards, problems


def all_cards(ctx) -> list[dict]:
    cards, _ = scan_cards(ctx)
    return cards


def load_card(ctx, id_value: str) -> dict:
    for card in all_cards(ctx):
        if card["name"] == id_value:
            return card
    raise lib.UsageError(f"identity: no identity {id_value!r}")


def problems(ctx, card: dict, schema: Kind) -> list[str]:
    where = card["path"].name
    problems: list[str] = []
    fm = card["fm"]
    body = card["body"]
    if not ID_RE.match(card["name"]):
        problems.append(f"{where}: ID-1 filename is not a PER ID")
    elif ID_RE.match(card["name"]).group("prefix") != schema.prefix:
        problems.append(f"{where}: ID-1 ID prefix does not match kind {schema.name}")
    if set(fm) != {"kind"} or fm.get("kind") != schema.name:
        problems.append(f"{where}: SHAPE-1 frontmatter must be exactly kind: {schema.name}")
    h1s = [line for line in body.splitlines() if line.startswith("# ")]
    if len(h1s) != 1 or not card["h1"]:
        problems.append(f"{where}: SHAPE-2 exactly one non-empty H1 is required")
    h2s = [line[3:].strip() for line in body.splitlines() if line.startswith("## ")]
    expected_sections = [section.name for section in schema.sections]
    if h2s != expected_sections:
        problems.append(f"{where}: SHAPE-3 sections must be {expected_sections}")
    lines = body.splitlines()
    h1_index = next((index for index, line in enumerate(lines) if line.startswith("# ")), None)
    if h1_index is not None:
        first_h2 = next((index for index, line in enumerate(lines) if line.startswith("## ")), len(lines))
        gloss = [line.strip() for line in lines[h1_index + 1 : first_h2] if line.strip()]
        if gloss and not schema.gloss:
            problems.append(f"{where}: SHAPE-3 kind {schema.name} does not allow a gloss")
        elif gloss and not (len(gloss) == 1 and gloss[0].startswith("*") and gloss[0].endswith("*") and len(gloss[0]) > 2):
            problems.append(f"{where}: SHAPE-3 between H1 and the first section only one optional italic gloss is allowed")
    if not lib.is_english(body):
        problems.append(f"{where}: LANG-1 the card is not English")
    if FILL in body:
        problems.append(f"{where}: SHAPE-3 the card still has a fill placeholder")
    if "\n|" in body or body.lstrip().startswith("|"):
        problems.append(f"{where}: SHAPE-3 the card must not contain a table")
    section_map = card["sections"]
    for section in schema.sections:
        text = section_map.get(section.name, "").strip()
        if not text:
            if section.required:
                problems.append(f"{where}: SHAPE-3 section {section.name!r} is empty")
            continue
        content = [line for line in text.splitlines() if line.strip()]
        if section.type == "paragraph":
            if any(line.lstrip().startswith("- ") for line in content):
                problems.append(f"{where}: SHAPE-3 {section.name} must be a paragraph")
        elif section.type in ("bullets", "recipient-bullets"):
            if not all(line.lstrip().startswith("- ") for line in content):
                problems.append(f"{where}: SHAPE-3 {section.name} must be bullets")
            if section.type == "recipient-bullets":
                for line in content:
                    if " — " not in line:
                        problems.append(f"{where}: SHAPE-3 every {section.name} item needs ' — <recipient>'")
    stamp = ID_RE.match(card["name"])
    if stamp:
        try:
            when = datetime.strptime(stamp.group("stamp"), "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
            if when > ctx.now_utc():
                problems.append(f"{where}: ID-1 ID time is in the future")
        except ValueError:
            problems.append(f"{where}: ID-1 ID time is invalid")
    return problems
