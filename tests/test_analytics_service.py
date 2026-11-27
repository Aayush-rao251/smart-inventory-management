"""Integration tests for dashboard metrics, reorder engine, and sample data seeding."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from src.models import ProductInput, SaleInput
from src.services.analytics_service import (
    compute_reorder_suggestions,
    get_category_sales_summary,
    get_category_stock_summary,
    get_dashboard_metrics,
    get_reorder_assumptions,
    get_top_products_summary,
)
from src.services.inventory_service import add_product
from src.services.sales_service import record_sale
from src.services.seed_service import clear_database, seed_sample_data


def test_dashboard_metrics_and_summaries(temp_db: Path) -> None:
    ref = date(2026, 11, 27)
    p1 = add_product(ProductInput("Milk", "Dairy", 10, 1.00, 2.00, "DairyCo", (ref + timedelta(days=3)).isoformat(), 5), db_path=temp_db)
    p2 = add_product(ProductInput("Chips", "Snacks", 4, 1.00, 2.50, "SnackCo", None, 5), db_path=temp_db)

    record_sale(SaleInput(product_id=p1.id, quantity_sold=2, sold_at=f"{ref.isoformat()} 10:00:00"), db_path=temp_db)

    metrics = get_dashboard_metrics(today=ref, db_path=temp_db)
    assert metrics["total_products"] == 2
    assert metrics["total_units"] == 12  # 8 Milk + 4 Chips
    assert metrics["stock_cost_value"] == 12.00
    assert metrics["stock_retail_value"] == 26.00  # 8*2.0 + 4*2.5
    assert metrics["total_revenue"] == 4.00
    assert metrics["total_cost"] == 2.00
    assert metrics["total_gross_profit"] == 2.00
    assert metrics["gross_margin_pct"] == 50.0
    assert metrics["low_stock_count"] == 1
    assert metrics["expiring_7_days_count"] == 1

    assert len(get_category_stock_summary(db_path=temp_db)) == 2
    assert len(get_category_sales_summary(db_path=temp_db)) == 1
    assert len(get_top_products_summary(db_path=temp_db)) == 1


def test_reorder_suggestions_math_and_assumptions(temp_db: Path) -> None:
    ref = date(2026, 11, 27)
    fast = add_product(ProductInput("Fast Item", "Beverages", 15, 2.00, 4.00, "SupA", None, 10), db_path=temp_db)
    slow_ok = add_product(ProductInput("Healthy Item", "Snacks", 100, 1.00, 2.00, "SupB", None, 10), db_path=temp_db)

    # 30 units sold in 30 days => avg_daily_sales = 1.0 unit/day
    # First add 30 stock so sale leaves 15 remaining
    record_sale(SaleInput(product_id=fast.id, quantity_sold=5, sold_at=f"{(ref - timedelta(days=5)).isoformat()} 12:00:00"), db_path=temp_db)
    # fast now has 10 units left; let's verify reorder math with lookback=10, lead=7, coverage=14:
    # 5 units / 10 days = 0.5/day; reorder_point = ceil(0.5*7) + 10 = 4 + 10 = 14; 10 <= 14 -> reorder!
    # target = ceil(0.5*21) + 10 = 11 + 10 = 21; suggested = 21 - 10 = 11
    reorder_df = compute_reorder_suggestions(
        lookback_days=10,
        lead_time_days=7,
        coverage_days=14,
        today=ref,
        db_path=temp_db,
    )
    assert len(reorder_df) == 1
    row = reorder_df.iloc[0]
    assert row["Product Name"] == "Fast Item"
    assert int(row["Suggested Order Qty"]) == 11
    assert float(row["Est. Reorder Cost"]) == 22.00
    assert slow_ok.name not in reorder_df["Product Name"].values

    assumptions = get_reorder_assumptions(10, 7, 14)
    assert len(assumptions) >= 5


def test_seed_sample_data_and_clear(temp_db: Path) -> None:
    ref = date(2026, 11, 27)
    prod_count, sale_count = seed_sample_data(today=ref, reset_existing=True, db_path=temp_db)
    assert prod_count >= 15
    assert sale_count >= 30

    metrics = get_dashboard_metrics(today=ref, db_path=temp_db)
    assert metrics["total_products"] == prod_count
    assert metrics["total_transactions"] == sale_count
    assert metrics["expired_count"] >= 1
    assert metrics["expiring_7_days_count"] >= 1
    assert metrics["expiring_30_days_count"] >= 1
    assert metrics["low_stock_count"] >= 1

    clear_database(db_path=temp_db)
    cleared_metrics = get_dashboard_metrics(today=ref, db_path=temp_db)
    assert cleared_metrics["total_products"] == 0
    assert cleared_metrics["total_transactions"] == 0
