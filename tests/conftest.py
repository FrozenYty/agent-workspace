"""Pytest fixtures for a temporary workspace copy."""

from __future__ import annotations

import pytest

from tests.support import ROOT, ReferenceWorkspace, copy_workspace

(ROOT / "tmp" / "cache" / "pytest" / "tmp").mkdir(parents=True, exist_ok=True)


@pytest.fixture(scope="session")
def _reference_workspace(tmp_path_factory):
    return ReferenceWorkspace(copy_workspace(tmp_path_factory.mktemp("reference")))


@pytest.fixture
def workspace(_reference_workspace):
    _reference_workspace.reset()
    yield _reference_workspace.root
    _reference_workspace.reset()
