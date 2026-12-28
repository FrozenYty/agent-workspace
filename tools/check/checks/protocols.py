"""Tool protocol declarations and protocol manifests."""

from __future__ import annotations

import re
import sys
sys.dont_write_bytecode = True
import tomllib
from pathlib import Path

import lib

PROTOCOL_VALUES = ("none", "protocol.toml", "protocols")
NAME_RE = re.compile(r"^[a-z][a-z0-9-]*$")
PARAM_KINDS = ("flag", "value", "option", "positional")


def _load_manifest(path: Path) -> tuple[dict | None, str | None]:
    try:
        with path.open("rb") as handle:
            return tomllib.load(handle), None
    except (OSError, tomllib.TOMLDecodeError) as exc:
        return None, str(exc)


def _tool_commands(tool: Path) -> set[tuple[str, ...]]:
    data, error = _load_manifest(tool / "tool.toml")
    if error or data is None:
        return set()
    return {tuple(command.get("path", [])) for command in data.get("commands", []) if isinstance(command, dict)}


def discover(ctx) -> tuple[list[dict], list[str]]:
    """Return protocol locations allowed by each tool's posture, plus posture problems."""
    tools = ctx.root / "tools"
    found: list[dict] = []
    problems: list[str] = []
    for manifest_path in sorted(tools.glob("*/tool.toml")):
        tool = manifest_path.parent
        tool_name = tool.name
        where = f"tools/{tool_name}/tool.toml"
        data, error = _load_manifest(manifest_path)
        if error or data is None:
            problems.append(f"{where}: PROTO-1 unreadable tool manifest: {error}")
            continue
        protocol = data.get("protocol")
        if data.get("stm") is not None:
            problems.append(f"{where}: PROTO-1 declare protocol, not stm; stm belongs to protocol.toml")
        if protocol not in PROTOCOL_VALUES:
            problems.append(f"{where}: PROTO-1 protocol must be one of {list(PROTOCOL_VALUES)}")
            continue
        if protocol == "none":
            for relative in ("protocol.toml", "stm.md", "protocols"):
                if (tool / relative).exists():
                    problems.append(f"tools/{tool_name}/{relative}: PROTO-2 protocol = none but a protocol file or directory exists")
            continue
        if protocol == "protocol.toml":
            if (tool / "protocols").exists():
                problems.append(f"tools/{tool_name}/protocols: PROTO-2 protocol = protocol.toml but protocols directory exists")
            manifest = tool / "protocol.toml"
            if not manifest.exists():
                problems.append(f"tools/{tool_name}/protocol.toml: PROTO-2 protocol = protocol.toml but protocol.toml is missing")
                if (tool / "stm.md").exists():
                    problems.append(f"tools/{tool_name}/stm.md: PROTO-2 STM has no protocol manifest")
                continue
            found.append(
                {
                    "tool": tool_name,
                    "tool_dir": tool,
                    "manifest": manifest,
                    "stm": tool / "stm.md",
                    "multi": False,
                    "where": f"tools/{tool_name}/protocol.toml",
                }
            )
            continue
        # protocol == "protocols"
        for relative in ("protocol.toml", "stm.md"):
            if (tool / relative).exists():
                problems.append(f"tools/{tool_name}/{relative}: PROTO-2 protocol = protocols but root {relative} exists")
        root = tool / "protocols"
        if not root.is_dir():
            problems.append(f"tools/{tool_name}/protocols: PROTO-2 protocol = protocols but protocols directory is missing")
            continue
        directories = sorted(path for path in root.iterdir() if path.is_dir())
        if not directories:
            problems.append(f"tools/{tool_name}/protocols: PROTO-2 protocols directory has no protocols")
        for directory in directories:
            manifest = directory / "protocol.toml"
            if not manifest.exists():
                problems.append(f"tools/{tool_name}/protocols/{directory.name}: PROTO-2 protocol.toml is missing")
                continue
            found.append(
                {
                    "tool": tool_name,
                    "tool_dir": tool,
                    "manifest": manifest,
                    "stm": directory / "stm.md",
                    "multi": True,
                    "where": f"tools/{tool_name}/protocols/{directory.name}/protocol.toml",
                }
            )
    return found, problems


def _manifest_problems(item: dict, ctx) -> list[str]:
    where = item["where"]
    data, error = _load_manifest(item["manifest"])
    if error or data is None:
        return [f"{where}: PROTO-3 unreadable protocol manifest: {error}"]
    problems: list[str] = []
    if data.get("schema") != 1:
        problems.append(f"{where}: PROTO-3 schema must be 1")
    if data.get("surface") != item["tool"]:
        problems.append(f"{where}: PROTO-3 surface must be {item['tool']!r}")
    if data.get("surface_api") != 1:
        problems.append(f"{where}: PROTO-3 surface_api must be 1")
    protocol = data.get("protocol")
    if not isinstance(protocol, str) or not NAME_RE.match(protocol):
        problems.append(f"{where}: PROTO-3 protocol must be a lowercase kebab name")
    elif item["multi"] and protocol != item["manifest"].parent.name:
        problems.append(f"{where}: PROTO-3 protocol must match its folder")
    if data.get("stm") != "stm.md":
        problems.append(f"{where}: PROTO-3 protocol manifest must declare stm = \"stm.md\"")
    if not str(data.get("summary") or "").strip():
        problems.append(f"{where}: PROTO-3 summary is required")
    if not str(data.get("description") or "").strip():
        problems.append(f"{where}: PROTO-3 description is required")
    entry = data.get("entry")
    if item["multi"]:
        if not entry:
            problems.append(f"{where}: PROTO-3 a protocol in protocols/ needs an entry module")
        elif not (item["manifest"].parent / str(entry)).is_file():
            problems.append(f"{where}: PROTO-3 entry module {entry!r} is missing")
    elif entry is not None:
        problems.append(f"{where}: PROTO-3 a single root protocol has no per-protocol module")

    prefix = data.get("prefix")
    identity = data.get("identity")
    config = ctx.config
    if prefix is not None and identity is not None:
        problems.append(f"{where}: PROTO-3 declare prefix or identity, not both")
    elif prefix is not None:
        if not isinstance(prefix, str) or len(prefix) != int(config.get("ids", {}).get("prefix_length", 3)):
            problems.append(f"{where}: PROTO-3 prefix must use the configured id length")
        elif prefix not in lib.prefix_registry(config):
            problems.append(f"{where}: PROTO-3 prefix {prefix!r} is not registered in config.toml")
    elif identity != "name":
        problems.append(f"{where}: PROTO-3 declare a registered prefix or identity = \"name\"")

    for key in ("kind_contract", "source_contract"):
        value = data.get(key)
        if value is not None and (not isinstance(value, int) or value <= 0):
            problems.append(f"{where}: PROTO-3 {key} must be a positive integer")

    states = data.get("states")
    state_names: list[str] = []
    if not isinstance(states, list) or not states:
        problems.append(f"{where}: PROTO-3 states must be a non-empty list")
    else:
        for state in states:
            if not isinstance(state, dict):
                problems.append(f"{where}: PROTO-3 state entries must be tables")
                continue
            name = state.get("name")
            if not isinstance(name, str) or not name:
                problems.append(f"{where}: PROTO-3 state needs a name")
            elif name in state_names:
                problems.append(f"{where}: PROTO-3 duplicate state {name!r}")
            else:
                state_names.append(name)
            if not str(state.get("summary") or "").strip():
                problems.append(f"{where}: PROTO-3 state {name!r} needs a summary")
    initial = data.get("initial")
    if initial not in state_names:
        problems.append(f"{where}: PROTO-3 initial must be a declared state")
    terminal = data.get("terminal")
    if not isinstance(terminal, list):
        problems.append(f"{where}: PROTO-3 terminal must be a list (it may be empty)")
    else:
        for name in terminal:
            if name not in state_names:
                problems.append(f"{where}: PROTO-3 terminal {name!r} is not a declared state")
        if initial in terminal:
            problems.append(f"{where}: PROTO-3 the initial state cannot be terminal")

    fields = data.get("fields")
    field_names: list[str] = []
    field_types: dict[str, str] = {}
    if not isinstance(fields, list) or not fields:
        problems.append(f"{where}: PROTO-3 fields must be a non-empty list")
    else:
        for field in fields:
            if not isinstance(field, dict):
                problems.append(f"{where}: PROTO-3 field entries must be tables")
                continue
            name = field.get("name")
            if not isinstance(name, str) or not name:
                problems.append(f"{where}: PROTO-3 field needs a name")
            elif name in field_names:
                problems.append(f"{where}: PROTO-3 duplicate field {name!r}")
            else:
                field_names.append(name)
            if not isinstance(field.get("type"), str) or not field.get("type"):
                problems.append(f"{where}: PROTO-3 field {name!r} needs a type")
            elif isinstance(name, str) and name:
                field_types[name] = field["type"]
            if not isinstance(field.get("required"), bool):
                problems.append(f"{where}: PROTO-3 field {name!r} needs required = true|false")
            if not str(field.get("summary") or "").strip():
                problems.append(f"{where}: PROTO-3 field {name!r} needs a summary")
            if field.get("type") == "enum" and not field.get("values"):
                problems.append(f"{where}: PROTO-3 enum field {name!r} needs values")
    status_field = data.get("status_field")
    if status_field is not None and status_field not in field_names:
        problems.append(f"{where}: PROTO-3 status_field must name a declared field")
    terminal_time = data.get("terminal_time")
    if terminal_time is not None:
        if not isinstance(terminal_time, str) or terminal_time not in field_names:
            problems.append(f"{where}: PROTO-3 terminal_time must name a declared field")
        elif field_types.get(terminal_time) != "timestamp":
            problems.append(f"{where}: PROTO-3 terminal_time must name a timestamp field")
        elif isinstance(terminal, list) and not terminal:
            problems.append(f"{where}: PROTO-3 terminal_time belongs only to a protocol with terminal states")
    elif isinstance(terminal, list) and terminal:
        problems.append(f"{where}: PROTO-3 terminal states need a terminal_time field")
    event_log = data.get("event_log")
    if event_log is not None and (not isinstance(event_log, str) or not event_log.strip()):
        problems.append(f"{where}: PROTO-3 event_log must name a generated section")

    commands = data.get("commands")
    command_names: list[str] = []
    if not isinstance(commands, list) or not commands:
        problems.append(f"{where}: PROTO-3 commands must be a non-empty list")
    else:
        for command in commands:
            if not isinstance(command, dict):
                problems.append(f"{where}: PROTO-3 command entries must be tables")
                continue
            name = command.get("name")
            if not isinstance(name, str) or not name:
                problems.append(f"{where}: PROTO-3 command needs a name")
            elif name in command_names:
                problems.append(f"{where}: PROTO-3 duplicate command {name!r}")
            else:
                command_names.append(name)
            if not str(command.get("summary") or "").strip():
                problems.append(f"{where}: PROTO-3 command {name!r} needs a summary")
            for flag in ("mutates", "requires_session"):
                if flag in command and not isinstance(command[flag], bool):
                    problems.append(f"{where}: PROTO-3 command {name!r} {flag} must be true|false")
            emits = command.get("emits", [])
            if not isinstance(emits, list):
                problems.append(f"{where}: PROTO-3 command {name!r} emits must be a list")
            else:
                seen_events: set[str] = set()
                for event in emits:
                    if not isinstance(event, str) or not event.strip():
                        problems.append(
                            f"{where}: PROTO-3 command {name!r} emits must contain event names"
                        )
                    elif event in seen_events:
                        problems.append(f"{where}: PROTO-3 command {name!r} emits {event!r} twice")
                    else:
                        seen_events.add(event)
            params = command.get("params", [])
            if not isinstance(params, list):
                problems.append(f"{where}: PROTO-3 command {name!r} params must be a list")
                continue
            for param in params:
                if not isinstance(param, dict) or not param.get("name"):
                    problems.append(f"{where}: PROTO-3 command {name!r} param needs a name")
                    continue
                if param.get("kind") not in PARAM_KINDS:
                    problems.append(f"{where}: PROTO-3 command {name!r} param {param.get('name')!r} has an unknown kind")
                if not isinstance(param.get("required"), bool):
                    problems.append(f"{where}: PROTO-3 command {name!r} param {param.get('name')!r} needs required")
    if not item["multi"]:
        engine = _tool_commands(item["tool_dir"])
        for name in command_names:
            if (name,) in engine:
                problems.append(f"{where}: PROTO-3 protocol command {name!r} collides with a tool command")

    sections = data.get("sections")
    if not isinstance(sections, list) or not sections:
        problems.append(f"{where}: PROTO-3 sections must be a non-empty list")
    else:
        seen_views: set[str] = set()
        for section in sections:
            if not isinstance(section, dict):
                problems.append(f"{where}: PROTO-3 section entries must be tables")
                continue
            view = section.get("view")
            if not isinstance(view, str) or not view:
                problems.append(f"{where}: PROTO-3 section needs a view")
            elif view in seen_views:
                problems.append(f"{where}: PROTO-3 duplicate view {view!r}")
            else:
                seen_views.add(view)
            if not str(section.get("title") or "").strip():
                problems.append(f"{where}: PROTO-3 section {view!r} needs a title")
            if "counts" in section and not isinstance(section["counts"], str):
                problems.append(f"{where}: PROTO-3 section {view!r} counts must be a string")
    return problems


def problems(ctx) -> list[str]:
    found, found_problems = discover(ctx)
    problems = list(found_problems)
    for item in found:
        problems.extend(_manifest_problems(item, ctx))
    return problems
