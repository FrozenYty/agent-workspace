import tomllib
from pathlib import Path


def _text(workspace: Path, relative: str) -> str:
    return (workspace / relative).read_text(encoding="utf-8")


def _flat(text: str) -> str:
    return " ".join(text.split())


def test_onboarding_surfaces_are_linked(workspace):
    readme = _text(workspace, "README.md")
    agents = _text(workspace, "AGENTS.md")
    start = _text(workspace, "docs/how-to/start.md")
    policy = _text(workspace, "docs/reference/optional-tools.md")
    router = _text(workspace, "docs/README.md")

    assert "docs/how-to/start.md" in readme
    assert "docs/README.md" in readme
    assert "docs/reference/concepts.md" in readme
    assert "docs/how-to/apply-template-update.md" in readme
    assert "docs/reference/optional-tools.md" in readme
    assert "docs/reference/roles.md" in readme
    assert "Offer every optional tool one at a time" in readme
    assert "docs/how-to/start.md" in agents
    assert "docs/reference/optional-tools.md" in agents
    for target in (
        "../reference/optional-tools.md",
        "../reference/roles.md",
        "specialize.md",
    ):
        assert target in start
    assert "how-to/start.md" in router
    assert "reference/concepts.md" in router
    assert "how-to/apply-template-update.md" in router
    assert "../tools/update/README.md" in router
    assert "reference/optional-tools.md" in router
    assert "reference/roles.md" in router
    assert "## Enablement" in policy
    assert "### Effects" in policy
    assert "### Disable and roll back" in policy


def test_generic_guidance_does_not_name_current_optional_tools(workspace):
    optional: list[str] = []
    for manifest in (workspace / "tools").glob("*/tool.toml"):
        with manifest.open("rb") as handle:
            data = tomllib.load(handle)
        if data.get("optional") is True:
            optional.append(data["name"])
    assert optional
    for relative in (
        "docs/how-to/start.md",
        "docs/how-to/specialize.md",
        "docs/reference/host-facts.md",
    ):
        text = _text(workspace, relative)
        for name in optional:
            assert name not in text, f"{relative} names optional tool {name}"


def test_agents_start_uses_the_generated_startup_view(workspace):
    agents = _text(workspace, "AGENTS.md")
    start = agents.split("## Start", 1)[1].split("\n## ", 1)[0]
    flat = _flat(start)
    assert "python tools/tools.py startup" in flat
    assert "ascending order" in flat
    assert "owner README" in flat


def test_startup_view_carries_the_handbook_routes_step(workspace):
    from tests.support import run_ws

    result = run_ws(workspace, "startup", session=None)
    assert result.ok, result.stderr
    assert "python tools/tools.py handbook routes" in result.stdout
    assert "tools/handbook/README.md#start" in result.stdout


def test_setup_keeps_the_required_handbook_empty(workspace):
    start = _text(workspace, "docs/how-to/start.md")
    specialize = _text(workspace, "docs/how-to/specialize.md")
    flat_start = _flat(start)
    flat_specialize = _flat(specialize)
    assert "Do not create, fill or index a handbook page during setup" in flat_start
    assert "setup never authors a page" in flat_start
    assert "setup never creates a page" in flat_specialize
    assert "no page was authored for setup" in flat_specialize
    assert "handbook" in _text(workspace, "docs/reference/optional-tools.md")
