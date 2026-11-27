"""Integration tests for sales recording, stock safety, profit math, and reports."""

from __future__ import annotations

import sqlite3
from datetime import date
from pathlib import Path

import pytest

from src.database import get_connection
from src.exceptions import InsufficientStockError
from src.models import ProductInput, SaleInput
from src.services.inventory_service import add_product, get_product
from src.services.sales_service import (
    get_date_wise_sales_report,
    list_sales,
    record_cart_sales,
    record_sale,
    sales_to_dataframe,
)


def test_record_sale_reduces_stock_and_calculates_profit(temp_db: Path) -> None:
    prod = add_product(
        ProductInput("Arabica Coffee", "Beverages", 10, 4.50, 7.95, "RoastCraft", None, 3),
        db_path=temp_db,
    )

    sale = record_sale(
        SaleInput(product_id=prod.id, quantity_sold=4, sold_at="2026-11-26 11:15:00", notes="POS"),
        db_path=temp_db,
    )
    assert sale.total_revenue == 31.80
    assert sale.total_cost == 18.00
    assert sale.gross_profit == 13.80

    refreshed = get_product(prod.id, db_path=temp_db)
    assert refreshed.quantity == 6


def test_prevent_insufficient_stock_and_negative_inventory(temp_db: Path) -> None:
    prod = add_product(
        ProductInput("Batteries 4pk", "Household", 3, 2.00, 4.50, "VoltMax", None, 5),
        db_path=temp_db,
    )

    with pytest.raises(InsufficientStockError):
        record_sale(SaleInput(product_id=prod.id, quantity_sold=4), db_path=temp_db)

    # Stock must remain untouched
    assert get_product(prod.id, db_path=temp_db).quantity == 3

    # Database CHECK constraint must also prevent negative stock at SQL layer
    conn = get_connection(temp_db)
    try:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("UPDATE products SET quantity = -1 WHERE id = ?;", (prod.id,))
    finally:
        conn.close()


def test_cart_sales_atomic_rollback_on_insufficient_stock(temp_db: Path) -> None:
    p1 = add_product(ProductInput("Item A", "Groceries", 10, 1.0, 2.0, "Sup1", None, 2), db_path=temp_db)
    p2 = add_product(ProductInput("Item B", "Groceries", 2, 1.0, 2.0, "Sup1", None, 2), db_path=temp_db)

    with pytest.raises(InsufficientStockError):
        record_cart_sales(
            [
                SaleInput(product_id=p1.id, quantity_sold=5),
                SaleInput(product_id=p2.id, quantity_sold=3),  # Exceeds available stock of 2
            ],
            db_path=temp_db,
        )

    # Both items must roll back cleanly
    assert get_product(p1.id, db_path=temp_db).quantity == 10
    assert get_product(p2.id, db_path=temp_db).quantity == 2
    assert len(list_sales(db_path=temp_db)) == 0


def test_date_wise_sales_report_and_csv_dataframe(temp_db: Path) -> None:
    p1 = add_product(ProductInput("Rice 2kg", "Groceries", 20, 3.00, 5.50, "GrainCo", None, 5), db_path=temp_db)
    p2 = add_product(ProductInput("Tea 25pk", "Beverages", 20, 1.50, 3.25, "TeaCo", None, 5), db_path=temp_db)

    record_sale(SaleInput(product_id=p1.id, quantity_sold=2, sold_at="2026-11-25 10:00:00"), db_path=temp_db)
    record_sale(SaleInput(product_id=p2.id, quantity_sold=4, sold_at="2026-11-25 15:00:00"), db_path=temp_db)
    record_sale(SaleInput(product_id=p1.id, quantity_sold=1, sold_at="2026-11-26 12:00:00"), db_path=temp_db)

    report = get_date_wise_sales_report(
        start_date=date(2026, 11, 25),
        end_date=date(2026, 11, 26),
        db_path=temp_db,
    )
    assert len(report) == 2
    day_25 = report[report["Date"] == "2026-11-25"].iloc[0]
    assert int(day_25["Transactions"]) == 2
    assert int(day_25["Units Sold"]) == 6
    assert float(day_25["Revenue"]) == 24.00  # 2*5.50 + 4*3.25
    assert float(day_25["Cost"]) == 12.00     # 2*3.00 + 4*1.50
    assert float(day_25["Gross Profit"]) == 12.00

    sales_df = sales_to_dataframe(list_sales(db_path=temp_db))
    assert len(sales_df) == 3
    assert "Gross Profit" in sales_df.columns
