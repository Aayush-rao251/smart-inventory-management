"""Pytest fixtures providing isolated temporary SQLite databases."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.database import init_db


@pytest.fixture()
def temp_db(tmp_path: Path) -> Path:
    """Create a fresh temporary SQLite database for each test."""
    db_path = tmp_path / "test_inventory.db"
    init_db(db_path)
    return db_path
