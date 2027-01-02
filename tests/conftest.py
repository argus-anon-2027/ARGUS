"""Shared pytest fixtures for ARGUS."""
from __future__ import annotations
from pathlib import Path
import pytest
from argus.config import Settings

@pytest.fixture
def offline_settings(tmp_path: Path) -> Settings:
    return Settings.offline(tmp_path / "runs")
