"""Sales recording, inventory deduction, sales history, and date-wise report services."""

from __future__ import annotations

import sqlite3
from datetime import date
from typing import Any, Optional

import pandas as pd

from src.database import PathLike, get_connection, init_db, transaction
from src.exceptions import InsufficientStockError, ProductNotFoundError, ValidationError
from src.models import Sale, SaleInput


def _row_to_sale(row: sqlite3.Row) -> Sale:
    return Sale(
        id=int(row["id"]),
        product_id=int(row["product_id"]) if row["product_id"] is not None else None,
        product_name=str(row["product_name"]),
        category=str(row["category"]),
        quantity_sold=int(row["quantity_sold"]),
        unit_purchase_price=round(float(row["unit_purchase_price"]), 2),
        unit_selling_price=round(float(row["unit_selling_price"]), 2),
        total_revenue=round(float(row["total_revenue"]), 2),
        total_cost=round(float(row["total_cost"]), 2),
        gross_profit=round(float(row["gross_profit"]), 2),
        sold_at=str(row["sold_at"]),
        notes=str(row["notes"] or ""),
    )


def _record_single_sale_in_tx(conn: sqlite3.Connection, sale_input: SaleInput) -> Sale:
    if sale_input.quantity_sold <= 0:
        raise ValidationError("Quantity sold must be greater than zero.")

    product_row = conn.execute(
        "SELECT * FROM products WHERE id = ?;",
        (sale_input.product_id,),
    ).fetchone()
    if product_row is None:
        raise ProductNotFoundError(f"Product with ID {sale_input.product_id} was not found.")

    available_qty = int(product_row["quantity"])
    if available_qty < sale_input.quantity_sold:
        raise InsufficientStockError(
            f"Insufficient stock for '{product_row['name']}'. "
            f"Available: {available_qty}, requested: {sale_input.quantity_sold}."
        )

    update_cursor = conn.execute(
        """
        UPDATE products
        SET quantity = quantity - ?,
            updated_at = datetime('now', 'localtime')
        WHERE id = ? AND quantity >= ?;
        """,
        (sale_input.quantity_sold, sale_input.product_id, sale_input.quantity_sold),
    )
    if update_cursor.rowcount != 1:
        raise InsufficientStockError(
            f"Insufficient stock for '{product_row['name']}' during atomic update."
        )

    unit_purchase = round(float(product_row["purchase_price"]), 2)
    unit_selling = round(float(product_row["selling_price"]), 2)
    total_revenue = round(unit_selling * sale_input.quantity_sold, 2)
    total_cost = round(unit_purchase * sale_input.quantity_sold, 2)
    gross_profit = round(total_revenue - total_cost, 2)
    sold_at = sale_input.sold_at or conn.execute("SELECT datetime('now', 'localtime');").fetchone()[0]

    insert_cursor = conn.execute(
        """
        INSERT INTO sales (
            product_id, product_name, category, quantity_sold,
            unit_purchase_price, unit_selling_price,
            total_revenue, total_cost, gross_profit,
            sold_at, notes
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            int(product_row["id"]),
            str(product_row["name"]),
            str(product_row["category"]),
            sale_input.quantity_sold,
            unit_purchase,
            unit_selling,
            total_revenue,
            total_cost,
            gross_profit,
            sold_at,
            sale_input.notes,
        ),
    )
    sale_row = conn.execute(
        "SELECT * FROM sales WHERE id = ?;", (insert_cursor.lastrowid,)
    ).fetchone()
    return _row_to_sale(sale_row)


def record_sale(sale_input: SaleInput, db_path: Optional[PathLike] = None) -> Sale:
    """Atomically record a single sale and reduce product inventory."""
    init_db(db_path)
    with transaction(db_path) as conn:
        return _record_single_sale_in_tx(conn, sale_input)


def record_cart_sales(
    items: list[SaleInput],
    db_path: Optional[PathLike] = None,
) -> list[Sale]:
    """Atomically record multiple sales items; rolls back all if any fails."""
    if not items:
        raise ValidationError("Sale cart cannot be empty.")
    init_db(db_path)
    recorded: list[Sale] = []
    with transaction(db_path) as conn:
        for item in items:
            recorded.append(_record_single_sale_in_tx(conn, item))
    return recorded


def list_sales(
    *,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    category: str = "All",
    search: str = "",
    db_path: Optional[PathLike] = None,
) -> list[Sale]:
    """Return sales history matching optional date range, category, and text search."""
    init_db(db_path)
    clauses: list[str] = []
    params: list[Any] = []

    if start_date is not None:
        clauses.append("date(sold_at) >= ?")
        params.append(start_date.isoformat())
    if end_date is not None:
        clauses.append("date(sold_at) <= ?")
        params.append(end_date.isoformat())
    if category and category != "All":
        clauses.append("category = ?")
        params.append(category)

    clean_search = search.strip()
    if clean_search:
        like_term = f"%{clean_search}%"
        clauses.append("(product_name LIKE ? OR category LIKE ? OR notes LIKE ?)")
        params.extend([like_term, like_term, like_term])

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            f"SELECT * FROM sales {where_sql} ORDER BY sold_at DESC, id DESC;",
            params,
        ).fetchall()
        return [_row_to_sale(row) for row in rows]
    finally:
        conn.close()


def sales_to_dataframe(sales: list[Sale]) -> pd.DataFrame:
    """Convert sale records into a display/export-ready Pandas DataFrame."""
    columns = [
        "Sale ID",
        "Product ID",
        "Product Name",
        "Category",
        "Quantity Sold",
        "Unit Purchase Price",
        "Unit Selling Price",
        "Total Revenue",
        "Total Cost",
        "Gross Profit",
        "Profit Margin (%)",
        "Sold At",
        "Notes",
    ]
    if not sales:
        return pd.DataFrame(columns=columns)

    records: list[dict[str, Any]] = []
    for sale in sales:
        margin_pct = round((sale.gross_profit / sale.total_revenue) * 100, 2) if sale.total_revenue > 0 else 0.0
        records.append(
            {
                "Sale ID": sale.id,
                "Product ID": sale.product_id if sale.product_id is not None else "",
                "Product Name": sale.product_name,
                "Category": sale.category,
                "Quantity Sold": sale.quantity_sold,
                "Unit Purchase Price": sale.unit_purchase_price,
                "Unit Selling Price": sale.unit_selling_price,
                "Total Revenue": sale.total_revenue,
                "Total Cost": sale.total_cost,
                "Gross Profit": sale.gross_profit,
                "Profit Margin (%)": margin_pct,
                "Sold At": sale.sold_at,
                "Notes": sale.notes,
            }
        )
    return pd.DataFrame(records, columns=columns)


def get_date_wise_sales_report(
    *,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    category: str = "All",
    db_path: Optional[PathLike] = None,
) -> pd.DataFrame:
    """Aggregate sales by calendar date with accurate revenue, cost, and gross profit."""
    init_db(db_path)
    clauses: list[str] = []
    params: list[Any] = []

    if start_date is not None:
        clauses.append("date(sold_at) >= ?")
        params.append(start_date.isoformat())
    if end_date is not None:
        clauses.append("date(sold_at) <= ?")
        params.append(end_date.isoformat())
    if category and category != "All":
        clauses.append("category = ?")
        params.append(category)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            f"""
            SELECT
                date(sold_at) AS sale_date,
                COUNT(*) AS transactions,
                COALESCE(SUM(quantity_sold), 0) AS units_sold,
                ROUND(COALESCE(SUM(total_revenue), 0.0), 2) AS revenue,
                ROUND(COALESCE(SUM(total_cost), 0.0), 2) AS cost,
                ROUND(COALESCE(SUM(gross_profit), 0.0), 2) AS gross_profit
            FROM sales
            {where_sql}
            GROUP BY date(sold_at)
            ORDER BY sale_date DESC;
            """,
            params,
        ).fetchall()
    finally:
        conn.close()

    columns = [
        "Date",
        "Transactions",
        "Units Sold",
        "Revenue",
        "Cost",
        "Gross Profit",
        "Profit Margin (%)",
    ]
    if not rows:
        return pd.DataFrame(columns=columns)

    records: list[dict[str, Any]] = []
    for row in rows:
        revenue = round(float(row["revenue"]), 2)
        cost = round(float(row["cost"]), 2)
        profit = round(revenue - cost, 2)
        margin_pct = round((profit / revenue) * 100, 2) if revenue > 0 else 0.0
        records.append(
            {
                "Date": str(row["sale_date"]),
                "Transactions": int(row["transactions"]),
                "Units Sold": int(row["units_sold"]),
                "Revenue": revenue,
                "Cost": cost,
                "Gross Profit": profit,
                "Profit Margin (%)": margin_pct,
            }
        )
    return pd.DataFrame(records, columns=columns)
