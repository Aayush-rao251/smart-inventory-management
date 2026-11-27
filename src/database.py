"""SQLite database connection, schema initialization, and transaction utilities."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Optional, Union

from src.config import DEFAULT_DB_PATH

PathLike = Union[Path, str]


def resolve_db_path(db_path: Optional[PathLike] = None) -> Path:
    """Resolve database path and ensure its parent directory exists."""
    path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def get_connection(db_path: Optional[PathLike] = None) -> sqlite3.Connection:
    """Create a configured SQLite connection with foreign keys enabled."""
    resolved = resolve_db_path(db_path)
    conn = sqlite3.connect(str(resolved), timeout=15.0, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


@contextmanager
def transaction(db_path: Optional[PathLike] = None) -> Iterator[sqlite3.Connection]:
    """Execute a block inside an atomic IMMEDIATE SQLite transaction."""
    conn = get_connection(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE;")
        yield conn
        conn.execute("COMMIT;")
    except Exception:
        try:
            conn.execute("ROLLBACK;")
        except sqlite3.Error:
            pass
        raise
    finally:
        conn.close()


def init_db(db_path: Optional[PathLike] = None) -> Path:
    """Create database tables, constraints, and indexes if they do not exist."""
    resolved = resolve_db_path(db_path)
    with transaction(resolved) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                quantity INTEGER NOT NULL CHECK (quantity >= 0),
                purchase_price REAL NOT NULL CHECK (purchase_price >= 0),
                selling_price REAL NOT NULL CHECK (selling_price >= 0),
                supplier TEXT NOT NULL,
                expiry_date TEXT NULL,
                minimum_stock INTEGER NOT NULL DEFAULT 0 CHECK (minimum_stock >= 0),
                created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
            );
            """
        )
        conn.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS idx_products_name_supplier
            ON products (LOWER(name), LOWER(supplier));
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_products_category
            ON products (category);
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_products_expiry
            ON products (expiry_date);
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS sales (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NULL,
                product_name TEXT NOT NULL,
                category TEXT NOT NULL,
                quantity_sold INTEGER NOT NULL CHECK (quantity_sold > 0),
                unit_purchase_price REAL NOT NULL CHECK (unit_purchase_price >= 0),
                unit_selling_price REAL NOT NULL CHECK (unit_selling_price >= 0),
                total_revenue REAL NOT NULL CHECK (total_revenue >= 0),
                total_cost REAL NOT NULL CHECK (total_cost >= 0),
                gross_profit REAL NOT NULL,
                sold_at TEXT NOT NULL,
                notes TEXT NOT NULL DEFAULT '',
                FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE SET NULL
            );
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_sales_sold_at
            ON sales (sold_at);
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_sales_product_id
            ON sales (product_id);
            """
        )
    return resolved


def is_database_empty(db_path: Optional[PathLike] = None) -> bool:
    """Return True if the products and sales tables have zero rows."""
    init_db(db_path)
    conn = get_connection(db_path)
    try:
        product_count = conn.execute("SELECT COUNT(*) FROM products;").fetchone()[0]
        sale_count = conn.execute("SELECT COUNT(*) FROM sales;").fetchone()[0]
        return product_count == 0 and sale_count == 0
    finally:
        conn.close()
