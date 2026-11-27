"""Integration tests for inventory CRUD, search, alerts, and CSV export helpers."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import pytest

from src.exceptions import DuplicateProductError, ProductNotFoundError
from src.models import ProductInput, SaleInput
from src.services.inventory_service import (
    add_product,
    classify_expiry,
    classify_stock,
    delete_product,
    get_inventory_alerts,
    get_product,
    list_products,
    products_to_dataframe,
    update_product,
)
from src.services.sales_service import list_sales, record_sale


def test_product_crud_and_duplicate_guard(temp_db: Path) -> None:
    created = add_product(
        ProductInput("Whole Milk 1L", "Dairy & Bakery", 20, 1.40, 2.25, "Meadow Dairy", "2026-12-05", 8),
        db_path=temp_db,
    )
    assert created.id > 0
    assert created.name == "Whole Milk 1L"

    # Case-insensitive duplicate name + supplier must be rejected
    with pytest.raises(DuplicateProductError):
        add_product(
            ProductInput("whole milk 1l", "Dairy & Bakery", 5, 1.40, 2.25, "meadow dairy", None, 5),
            db_path=temp_db,
        )

    updated = update_product(
        created.id,
        ProductInput("Whole Milk 1L", "Dairy & Bakery", 30, 1.45, 2.40, "Meadow Dairy", "2026-12-10", 10),
        db_path=temp_db,
    )
    assert updated.quantity == 30
    assert updated.selling_price == 2.40

    fetched = get_product(created.id, db_path=temp_db)
    assert fetched.minimum_stock == 10

    # Record a sale then delete product; sales history must remain intact
    record_sale(SaleInput(product_id=created.id, quantity_sold=3, sold_at="2026-11-27 10:00:00"), db_path=temp_db)
    delete_product(created.id, db_path=temp_db)

    with pytest.raises(ProductNotFoundError):
        get_product(created.id, db_path=temp_db)

    sales = list_sales(db_path=temp_db)
    assert len(sales) == 1
    assert sales[0].product_id is None
    assert sales[0].product_name == "Whole Milk 1L"


def test_expiry_and_stock_classification_boundaries() -> None:
    ref = date(2026, 11, 27)
    assert classify_expiry(None, today=ref) == ("No Expiry", None)
    assert classify_expiry((ref - timedelta(days=1)).isoformat(), today=ref) == ("Expired", -1)
    assert classify_expiry(ref.isoformat(), today=ref) == ("Expiring <= 7d", 0)
    assert classify_expiry((ref + timedelta(days=7)).isoformat(), today=ref) == ("Expiring <= 7d", 7)
    assert classify_expiry((ref + timedelta(days=8)).isoformat(), today=ref) == ("Expiring <= 30d", 8)
    assert classify_expiry((ref + timedelta(days=30)).isoformat(), today=ref) == ("Expiring <= 30d", 30)
    assert classify_expiry((ref + timedelta(days=31)).isoformat(), today=ref) == ("Fresh", 31)

    assert classify_stock(0, 5) == "Out of Stock"
    assert classify_stock(5, 5) == "Low Stock"
    assert classify_stock(6, 5) == "In Stock"


def test_search_filters_alerts_and_dataframe(temp_db: Path) -> None:
    ref = date(2026, 11, 27)
    add_product(ProductInput("Expired Yogurt", "Dairy", 4, 1.0, 2.0, "DairyCo", (ref - timedelta(days=2)).isoformat(), 5), db_path=temp_db)
    add_product(ProductInput("Soon Juice", "Beverages", 0, 1.5, 3.0, "OrchardCo", (ref + timedelta(days=5)).isoformat(), 6), db_path=temp_db)
    add_product(ProductInput("Month Oats", "Groceries", 15, 2.0, 3.5, "GrainCo", (ref + timedelta(days=20)).isoformat(), 5), db_path=temp_db)
    add_product(ProductInput("Notebook", "Stationery", 25, 1.2, 3.0, "PaperCo", None, 5), db_path=temp_db)

    assert len(list_products(search="OrchardCo", today=ref, db_path=temp_db)) == 1
    assert len(list_products(category="Groceries", today=ref, db_path=temp_db)) == 1
    assert len(list_products(stock_filter="Out of Stock", today=ref, db_path=temp_db)) == 1
    assert len(list_products(expiry_filter="Expiring <= 7d", today=ref, db_path=temp_db)) == 1

    alerts = get_inventory_alerts(today=ref, db_path=temp_db)
    assert len(alerts["out_of_stock"]) == 1
    assert len(alerts["low_stock"]) == 2
    assert len(alerts["expired"]) == 1
    assert len(alerts["expiring_7_days"]) == 1
    assert len(alerts["expiring_30_days"]) == 1

    df = products_to_dataframe(list_products(today=ref, db_path=temp_db), today=ref)
    assert len(df) == 4
    assert "Stock Value (Cost)" in df.columns
    assert "Expiry Status" in df.columns
