"""Application configuration and constants."""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR: Path = Path(__file__).resolve().parent.parent
DATA_DIR: Path = BASE_DIR / "data"
DEFAULT_DB_PATH: Path = Path(
    os.environ.get("SMART_INVENTORY_DB_PATH", str(DATA_DIR / "inventory.db"))
)

CURRENCY_SYMBOL: str = os.environ.get("SMART_INVENTORY_CURRENCY", "$")

DEFAULT_CATEGORIES: tuple[str, ...] = (
    "Groceries",
    "Beverages",
    "Dairy & Bakery",
    "Snacks",
    "Personal Care",
    "Household",
    "Stationery",
    "Electronics & Accessories",
    "Other",
)

EXPIRY_SOON_DAYS: int = 7
EXPIRY_UPCOMING_DAYS: int = 30

DEFAULT_LOOKBACK_DAYS: int = 30
DEFAULT_LEAD_TIME_DAYS: int = 7
DEFAULT_COVERAGE_DAYS: int = 14
