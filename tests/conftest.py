"""Pytest fixtures for a temporary workspace copy."""

from __future__ import annotations

import pytest

from tests.support import ROOT, copy_workspace

(ROOT / "tmp" / "cache" / "pytest" / "tmp").mkdir(parents=True, exist_ok=True)


@pytest.fixture
def workspace(tmp_path):
    return copy_workspace(tmp_path)
