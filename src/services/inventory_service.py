"""Inventory CRUD, search, valuation, and alert classification services."""

from __future__ import annotations

import sqlite3
from datetime import date
from typing import Any, Optional

import pandas as pd

from src.config import DEFAULT_CATEGORIES, EXPIRY_SOON_DAYS, EXPIRY_UPCOMING_DAYS
from src.database import PathLike, get_connection, init_db, transaction
from src.exceptions import DuplicateProductError, ProductNotFoundError
from src.models import Product, ProductInput


def _row_to_product(row: sqlite3.Row) -> Product:
    return Product(
        id=int(row["id"]),
        name=str(row["name"]),
        category=str(row["category"]),
        quantity=int(row["quantity"]),
        purchase_price=round(float(row["purchase_price"]), 2),
        selling_price=round(float(row["selling_price"]), 2),
        supplier=str(row["supplier"]),
        expiry_date=str(row["expiry_date"]) if row["expiry_date"] else None,
        minimum_stock=int(row["minimum_stock"]),
        created_at=str(row["created_at"]),
        updated_at=str(row["updated_at"]),
    )


def classify_expiry(
    expiry_date_str: Optional[str],
    today: Optional[date] = None,
) -> tuple[str, Optional[int]]:
    """Classify product expiry relative to today."""
    if not expiry_date_str:
        return "No Expiry", None
    ref_date = today or date.today()
    exp_date = date.fromisoformat(expiry_date_str)
    days_left = (exp_date - ref_date).days
    if days_left < 0:
        return "Expired", days_left
    if days_left <= EXPIRY_SOON_DAYS:
        return "Expiring <= 7d", days_left
    if days_left <= EXPIRY_UPCOMING_DAYS:
        return "Expiring <= 30d", days_left
    return "Fresh", days_left


def classify_stock(quantity: int, minimum_stock: int) -> str:
    """Classify product stock level against its minimum stock threshold."""
    if quantity <= 0:
        return "Out of Stock"
    if quantity <= minimum_stock:
        return "Low Stock"
    return "In Stock"


def add_product(payload: ProductInput, db_path: Optional[PathLike] = None) -> Product:
    """Insert a new product into the inventory database."""
    init_db(db_path)
    try:
        with transaction(db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO products (
                    name, category, quantity, purchase_price, selling_price,
                    supplier, expiry_date, minimum_stock, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, datetime('now', 'localtime'), datetime('now', 'localtime'));
                """,
                (
                    payload.name,
                    payload.category,
                    payload.quantity,
                    payload.purchase_price,
                    payload.selling_price,
                    payload.supplier,
                    payload.expiry_date,
                    payload.minimum_stock,
                ),
            )
            product_id = cursor.lastrowid
            row = conn.execute(
                "SELECT * FROM products WHERE id = ?;", (product_id,)
            ).fetchone()
            return _row_to_product(row)
    except sqlite3.IntegrityError as exc:
        if "idx_products_name_supplier" in str(exc) or "UNIQUE constraint failed" in str(exc):
            raise DuplicateProductError(
                f"Product '{payload.name}' from supplier '{payload.supplier}' already exists."
            ) from exc
        raise


def update_product(
    product_id: int,
    payload: ProductInput,
    db_path: Optional[PathLike] = None,
) -> Product:
    """Update an existing product's details."""
    init_db(db_path)
    try:
        with transaction(db_path) as conn:
            existing = conn.execute(
                "SELECT id FROM products WHERE id = ?;", (product_id,)
            ).fetchone()
            if existing is None:
                raise ProductNotFoundError(f"Product with ID {product_id} was not found.")

            conn.execute(
                """
                UPDATE products
                SET name = ?,
                    category = ?,
                    quantity = ?,
                    purchase_price = ?,
                    selling_price = ?,
                    supplier = ?,
                    expiry_date = ?,
                    minimum_stock = ?,
                    updated_at = datetime('now', 'localtime')
                WHERE id = ?;
                """,
                (
                    payload.name,
                    payload.category,
                    payload.quantity,
                    payload.purchase_price,
                    payload.selling_price,
                    payload.supplier,
                    payload.expiry_date,
                    payload.minimum_stock,
                    product_id,
                ),
            )
            row = conn.execute(
                "SELECT * FROM products WHERE id = ?;", (product_id,)
            ).fetchone()
            return _row_to_product(row)
    except sqlite3.IntegrityError as exc:
        if "idx_products_name_supplier" in str(exc) or "UNIQUE constraint failed" in str(exc):
            raise DuplicateProductError(
                f"Another product named '{payload.name}' from supplier '{payload.supplier}' already exists."
            ) from exc
        raise


def delete_product(product_id: int, db_path: Optional[PathLike] = None) -> None:
    """Delete a product from the catalog while preserving past sales snapshots."""
    init_db(db_path)
    with transaction(db_path) as conn:
        cursor = conn.execute("DELETE FROM products WHERE id = ?;", (product_id,))
        if cursor.rowcount == 0:
            raise ProductNotFoundError(f"Product with ID {product_id} was not found.")


def get_product(product_id: int, db_path: Optional[PathLike] = None) -> Product:
    """Fetch a single product by ID."""
    init_db(db_path)
    conn = get_connection(db_path)
    try:
        row = conn.execute("SELECT * FROM products WHERE id = ?;", (product_id,)).fetchone()
        if row is None:
            raise ProductNotFoundError(f"Product with ID {product_id} was not found.")
        return _row_to_product(row)
    finally:
        conn.close()


def get_categories(db_path: Optional[PathLike] = None) -> list[str]:
    """Return sorted distinct categories combining defaults and persisted values."""
    init_db(db_path)
    conn = get_connection(db_path)
    try:
        rows = conn.execute("SELECT DISTINCT category FROM products;").fetchall()
        categories = set(DEFAULT_CATEGORIES)
        categories.update(str(row["category"]) for row in rows if row["category"])
        return sorted(categories)
    finally:
        conn.close()


def list_products(
    *,
    search: str = "",
    category: str = "All",
    stock_filter: str = "All",
    expiry_filter: str = "All",
    today: Optional[date] = None,
    db_path: Optional[PathLike] = None,
) -> list[Product]:
    """Query products with parameterized filters for search, category, stock, and expiry."""
    init_db(db_path)
    clauses: list[str] = []
    params: list[Any] = []

    clean_search = search.strip()
    if clean_search:
        like_term = f"%{clean_search}%"
        clauses.append("(name LIKE ? OR category LIKE ? OR supplier LIKE ?)")
        params.extend([like_term, like_term, like_term])

    if category and category != "All":
        clauses.append("category = ?")
        params.append(category)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            f"SELECT * FROM products {where_sql} ORDER BY LOWER(name) ASC;",
            params,
        ).fetchall()
        products = [_row_to_product(row) for row in rows]
    finally:
        conn.close()

    filtered: list[Product] = []
    for product in products:
        stock_status = classify_stock(product.quantity, product.minimum_stock)
        expiry_status, _ = classify_expiry(product.expiry_date, today=today)

        if stock_filter == "Low Stock Only" and stock_status != "Low Stock":
            continue
        if stock_filter == "Out of Stock" and stock_status != "Out of Stock":
            continue
        if stock_filter == "Low or Out of Stock" and stock_status not in ("Low Stock", "Out of Stock"):
            continue
        if stock_filter == "In Stock" and stock_status != "In Stock":
            continue

        if expiry_filter != "All" and expiry_status != expiry_filter:
            continue

        filtered.append(product)

    return filtered


def get_inventory_alerts(
    today: Optional[date] = None,
    db_path: Optional[PathLike] = None,
) -> dict[str, list[dict[str, Any]]]:
    """Return categorized low-stock and expiry alert lists."""
    products = list_products(db_path=db_path, today=today)
    alerts: dict[str, list[dict[str, Any]]] = {
        "out_of_stock": [],
        "low_stock": [],
        "expired": [],
        "expiring_7_days": [],
        "expiring_30_days": [],
    }

    for product in products:
        stock_status = classify_stock(product.quantity, product.minimum_stock)
        expiry_status, days_left = classify_expiry(product.expiry_date, today=today)

        base_entry = {
            "id": product.id,
            "name": product.name,
            "category": product.category,
            "supplier": product.supplier,
            "quantity": product.quantity,
            "minimum_stock": product.minimum_stock,
            "purchase_price": product.purchase_price,
            "selling_price": product.selling_price,
            "expiry_date": product.expiry_date or "N/A",
            "days_left": days_left,
            "stock_status": stock_status,
            "expiry_status": expiry_status,
        }

        if product.quantity == 0:
            alerts["out_of_stock"].append(base_entry)
        if product.quantity <= product.minimum_stock:
            alerts["low_stock"].append(base_entry)

        if expiry_status == "Expired":
            alerts["expired"].append(base_entry)
        elif expiry_status == "Expiring <= 7d":
            alerts["expiring_7_days"].append(base_entry)
        elif expiry_status == "Expiring <= 30d":
            alerts["expiring_30_days"].append(base_entry)

    alerts["expired"].sort(key=lambda item: item["days_left"] if item["days_left"] is not None else 0)
    alerts["expiring_7_days"].sort(key=lambda item: item["days_left"] if item["days_left"] is not None else 0)
    alerts["expiring_30_days"].sort(key=lambda item: item["days_left"] if item["days_left"] is not None else 0)
    alerts["low_stock"].sort(key=lambda item: (item["quantity"] - item["minimum_stock"], item["name"].lower()))
    return alerts


def products_to_dataframe(
    products: list[Product],
    today: Optional[date] = None,
) -> pd.DataFrame:
    """Convert product records into a display/export-ready Pandas DataFrame."""
    columns = [
        "ID",
        "Product Name",
        "Category",
        "Quantity",
        "Minimum Stock",
        "Stock Status",
        "Purchase Price",
        "Selling Price",
        "Unit Margin",
        "Stock Value (Cost)",
        "Stock Value (Retail)",
        "Supplier",
        "Expiry Date",
        "Days to Expiry",
        "Expiry Status",
        "Updated At",
    ]
    if not products:
        return pd.DataFrame(columns=columns)

    records: list[dict[str, Any]] = []
    for prod in products:
        stock_status = classify_stock(prod.quantity, prod.minimum_stock)
        expiry_status, days_left = classify_expiry(prod.expiry_date, today=today)
        unit_margin = round(prod.selling_price - prod.purchase_price, 2)
        records.append(
            {
                "ID": prod.id,
                "Product Name": prod.name,
                "Category": prod.category,
                "Quantity": prod.quantity,
                "Minimum Stock": prod.minimum_stock,
                "Stock Status": stock_status,
                "Purchase Price": prod.purchase_price,
                "Selling Price": prod.selling_price,
                "Unit Margin": unit_margin,
                "Stock Value (Cost)": round(prod.quantity * prod.purchase_price, 2),
                "Stock Value (Retail)": round(prod.quantity * prod.selling_price, 2),
                "Supplier": prod.supplier,
                "Expiry Date": prod.expiry_date or "",
                "Days to Expiry": days_left,
                "Expiry Status": expiry_status,
                "Updated At": prod.updated_at,
            }
        )
    return pd.DataFrame(records, columns=columns)
