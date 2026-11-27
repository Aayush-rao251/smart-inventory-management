"""Dashboard KPIs, chart aggregations, and demand-based reorder suggestions."""

from __future__ import annotations

import math
from datetime import date, timedelta
from typing import Any, Optional

import pandas as pd

from src.config import (
    DEFAULT_COVERAGE_DAYS,
    DEFAULT_LEAD_TIME_DAYS,
    DEFAULT_LOOKBACK_DAYS,
)
from src.database import PathLike, get_connection, init_db
from src.exceptions import ValidationError
from src.services.inventory_service import classify_stock, get_inventory_alerts, list_products


def get_dashboard_metrics(
    today: Optional[date] = None,
    db_path: Optional[PathLike] = None,
) -> dict[str, Any]:
    """Compute core inventory, sales, profit, and alert metrics from SQLite."""
    init_db(db_path)
    products = list_products(db_path=db_path, today=today)
    alerts = get_inventory_alerts(today=today, db_path=db_path)

    total_products = len(products)
    total_units = sum(p.quantity for p in products)
    stock_cost_value = round(sum(p.quantity * p.purchase_price for p in products), 2)
    stock_retail_value = round(sum(p.quantity * p.selling_price for p in products), 2)
    potential_stock_profit = round(stock_retail_value - stock_cost_value, 2)

    conn = get_connection(db_path)
    try:
        sales_row = conn.execute(
            """
            SELECT
                COUNT(*) AS total_transactions,
                COALESCE(SUM(quantity_sold), 0) AS total_units_sold,
                ROUND(COALESCE(SUM(total_revenue), 0.0), 2) AS total_revenue,
                ROUND(COALESCE(SUM(total_cost), 0.0), 2) AS total_cost,
                ROUND(COALESCE(SUM(gross_profit), 0.0), 2) AS total_gross_profit
            FROM sales;
            """
        ).fetchone()
    finally:
        conn.close()

    total_transactions = int(sales_row["total_transactions"])
    total_units_sold = int(sales_row["total_units_sold"])
    total_revenue = round(float(sales_row["total_revenue"]), 2)
    total_cost = round(float(sales_row["total_cost"]), 2)
    total_gross_profit = round(total_revenue - total_cost, 2)
    gross_margin_pct = (
        round((total_gross_profit / total_revenue) * 100, 2) if total_revenue > 0 else 0.0
    )

    low_stock_count = len(alerts["low_stock"])
    out_of_stock_count = len(alerts["out_of_stock"])
    expired_count = len(alerts["expired"])
    expiring_7_days_count = len(alerts["expiring_7_days"])
    expiring_30_days_count = len(alerts["expiring_30_days"])
    total_alerts_count = (
        low_stock_count + expired_count + expiring_7_days_count + expiring_30_days_count
    )

    return {
        "total_products": total_products,
        "total_units": total_units,
        "stock_cost_value": stock_cost_value,
        "stock_retail_value": stock_retail_value,
        "potential_stock_profit": potential_stock_profit,
        "total_transactions": total_transactions,
        "total_units_sold": total_units_sold,
        "total_revenue": total_revenue,
        "total_cost": total_cost,
        "total_gross_profit": total_gross_profit,
        "gross_margin_pct": gross_margin_pct,
        "low_stock_count": low_stock_count,
        "out_of_stock_count": out_of_stock_count,
        "expired_count": expired_count,
        "expiring_7_days_count": expiring_7_days_count,
        "expiring_30_days_count": expiring_30_days_count,
        "total_alerts_count": total_alerts_count,
    }


def get_category_stock_summary(db_path: Optional[PathLike] = None) -> pd.DataFrame:
    """Aggregate current stock units and valuation by category."""
    init_db(db_path)
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            """
            SELECT
                category,
                COUNT(*) AS product_count,
                COALESCE(SUM(quantity), 0) AS total_units,
                ROUND(COALESCE(SUM(quantity * purchase_price), 0.0), 2) AS stock_cost_value,
                ROUND(COALESCE(SUM(quantity * selling_price), 0.0), 2) AS stock_retail_value
            FROM products
            GROUP BY category
            ORDER BY stock_cost_value DESC, category ASC;
            """
        ).fetchall()
    finally:
        conn.close()

    columns = [
        "Category",
        "Products",
        "Total Units",
        "Stock Value (Cost)",
        "Stock Value (Retail)",
    ]
    if not rows:
        return pd.DataFrame(columns=columns)

    return pd.DataFrame(
        [
            {
                "Category": str(r["category"]),
                "Products": int(r["product_count"]),
                "Total Units": int(r["total_units"]),
                "Stock Value (Cost)": round(float(r["stock_cost_value"]), 2),
                "Stock Value (Retail)": round(float(r["stock_retail_value"]), 2),
            }
            for r in rows
        ],
        columns=columns,
    )


def get_category_sales_summary(
    *,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db_path: Optional[PathLike] = None,
) -> pd.DataFrame:
    """Aggregate sales units, revenue, cost, and gross profit by category."""
    init_db(db_path)
    clauses: list[str] = []
    params: list[Any] = []
    if start_date is not None:
        clauses.append("date(sold_at) >= ?")
        params.append(start_date.isoformat())
    if end_date is not None:
        clauses.append("date(sold_at) <= ?")
        params.append(end_date.isoformat())
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            f"""
            SELECT
                category,
                COUNT(*) AS transactions,
                COALESCE(SUM(quantity_sold), 0) AS units_sold,
                ROUND(COALESCE(SUM(total_revenue), 0.0), 2) AS revenue,
                ROUND(COALESCE(SUM(total_cost), 0.0), 2) AS cost
            FROM sales
            {where_sql}
            GROUP BY category
            ORDER BY revenue DESC, category ASC;
            """,
            params,
        ).fetchall()
    finally:
        conn.close()

    columns = ["Category", "Transactions", "Units Sold", "Revenue", "Cost", "Gross Profit"]
    if not rows:
        return pd.DataFrame(columns=columns)

    records: list[dict[str, Any]] = []
    for r in rows:
        rev = round(float(r["revenue"]), 2)
        cost = round(float(r["cost"]), 2)
        records.append(
            {
                "Category": str(r["category"]),
                "Transactions": int(r["transactions"]),
                "Units Sold": int(r["units_sold"]),
                "Revenue": rev,
                "Cost": cost,
                "Gross Profit": round(rev - cost, 2),
            }
        )
    return pd.DataFrame(records, columns=columns)


def get_top_products_summary(
    *,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    limit: int = 10,
    db_path: Optional[PathLike] = None,
) -> pd.DataFrame:
    """Return top-performing products ranked by revenue."""
    init_db(db_path)
    clauses: list[str] = []
    params: list[Any] = []
    if start_date is not None:
        clauses.append("date(sold_at) >= ?")
        params.append(start_date.isoformat())
    if end_date is not None:
        clauses.append("date(sold_at) <= ?")
        params.append(end_date.isoformat())
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    params.append(int(limit))

    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            f"""
            SELECT
                product_name,
                category,
                COALESCE(SUM(quantity_sold), 0) AS units_sold,
                ROUND(COALESCE(SUM(total_revenue), 0.0), 2) AS revenue,
                ROUND(COALESCE(SUM(total_cost), 0.0), 2) AS cost
            FROM sales
            {where_sql}
            GROUP BY product_name, category
            ORDER BY revenue DESC, units_sold DESC
            LIMIT ?;
            """,
            params,
        ).fetchall()
    finally:
        conn.close()

    columns = ["Product Name", "Category", "Units Sold", "Revenue", "Cost", "Gross Profit"]
    if not rows:
        return pd.DataFrame(columns=columns)

    records: list[dict[str, Any]] = []
    for r in rows:
        rev = round(float(r["revenue"]), 2)
        cost = round(float(r["cost"]), 2)
        records.append(
            {
                "Product Name": str(r["product_name"]),
                "Category": str(r["category"]),
                "Units Sold": int(r["units_sold"]),
                "Revenue": rev,
                "Cost": cost,
                "Gross Profit": round(rev - cost, 2),
            }
        )
    return pd.DataFrame(records, columns=columns)


def get_reorder_assumptions(
    lookback_days: int = DEFAULT_LOOKBACK_DAYS,
    lead_time_days: int = DEFAULT_LEAD_TIME_DAYS,
    coverage_days: int = DEFAULT_COVERAGE_DAYS,
) -> list[str]:
    """Return human-readable modeling assumptions used for reorder calculations."""
    return [
        f"Average daily demand = (Units sold over the last {lookback_days} days) / {lookback_days}.",
        "Demand is assumed to remain steady (uniform daily rate) across the upcoming replenishment cycle.",
        f"Reorder Point = ceil(Avg Daily Sales × {lead_time_days} lead-time days) + Minimum Stock (safety buffer).",
        (
            f"Target Stock = max(Minimum Stock, ceil(Avg Daily Sales × ({lead_time_days} + {coverage_days}) days) "
            "+ Minimum Stock) for items with recent sales, or Minimum Stock when recent sales are zero."
        ),
        "Suggested Order Qty = max(0, Target Stock - Current Stock) whenever Current Stock <= Reorder Point.",
        "Assumes zero pending/in-transit purchase orders and ignores supplier minimum order quantities (MOQ).",
    ]


def compute_reorder_suggestions(
    *,
    lookback_days: int = DEFAULT_LOOKBACK_DAYS,
    lead_time_days: int = DEFAULT_LEAD_TIME_DAYS,
    coverage_days: int = DEFAULT_COVERAGE_DAYS,
    today: Optional[date] = None,
    db_path: Optional[PathLike] = None,
) -> pd.DataFrame:
    """Calculate reorder recommendations from historical sales velocity and current stock."""
    if lookback_days <= 0:
        raise ValidationError("Lookback days must be greater than zero.")
    if lead_time_days < 0:
        raise ValidationError("Lead time days cannot be negative.")
    if coverage_days <= 0:
        raise ValidationError("Target coverage days must be greater than zero.")

    init_db(db_path)
    ref_date = today or date.today()
    window_start = (ref_date - timedelta(days=lookback_days - 1)).isoformat()
    window_end = ref_date.isoformat()

    products = list_products(db_path=db_path, today=ref_date)

    conn = get_connection(db_path)
    try:
        sales_rows = conn.execute(
            """
            SELECT
                product_id,
                COALESCE(SUM(quantity_sold), 0) AS units_sold_window
            FROM sales
            WHERE product_id IS NOT NULL
              AND date(sold_at) >= ?
              AND date(sold_at) <= ?
            GROUP BY product_id;
            """,
            (window_start, window_end),
        ).fetchall()
    finally:
        conn.close()

    sold_by_product: dict[int, int] = {
        int(row["product_id"]): int(row["units_sold_window"]) for row in sales_rows
    }

    columns = [
        "Product ID",
        "Product Name",
        "Category",
        "Supplier",
        "Current Stock",
        "Minimum Stock",
        "Stock Status",
        f"Units Sold ({lookback_days}d)",
        "Avg Daily Sales",
        "Days of Stock Left",
        "Reorder Point",
        "Target Stock",
        "Suggested Order Qty",
        "Unit Purchase Price",
        "Est. Reorder Cost",
        "Urgency",
        "Reason",
    ]
    if not products:
        return pd.DataFrame(columns=columns)

    urgency_rank = {"Critical": 0, "High": 1, "Monitor": 2}
    records: list[dict[str, Any]] = []

    for prod in products:
        sold_units = sold_by_product.get(prod.id, 0)
        avg_daily = round(sold_units / lookback_days, 2)
        stock_status = classify_stock(prod.quantity, prod.minimum_stock)

        reorder_point = math.ceil(avg_daily * lead_time_days) + prod.minimum_stock
        if avg_daily > 0:
            cycle_demand = math.ceil(avg_daily * (lead_time_days + coverage_days))
            target_stock = max(prod.minimum_stock, cycle_demand + prod.minimum_stock)
            days_left: Optional[float] = round(prod.quantity / avg_daily, 1)
        else:
            target_stock = prod.minimum_stock
            days_left = None

        needs_reorder = prod.quantity <= reorder_point
        suggested_qty = max(0, target_stock - prod.quantity) if needs_reorder else 0

        if not needs_reorder and prod.quantity > prod.minimum_stock:
            continue

        if prod.quantity == 0 or (days_left is not None and days_left <= lead_time_days):
            urgency = "Critical"
        elif prod.quantity <= prod.minimum_stock or prod.quantity <= reorder_point:
            urgency = "High"
        else:
            urgency = "Monitor"

        if prod.quantity == 0:
            reason = "Out of stock"
        elif prod.quantity <= prod.minimum_stock and avg_daily > 0:
            reason = "Below minimum stock with active demand"
        elif prod.quantity <= prod.minimum_stock:
            reason = "At or below minimum stock (no recent sales)"
        else:
            reason = f"Stock covers ~{days_left}d; below {lead_time_days}d lead-time reorder point"

        records.append(
            {
                "Product ID": prod.id,
                "Product Name": prod.name,
                "Category": prod.category,
                "Supplier": prod.supplier,
                "Current Stock": prod.quantity,
                "Minimum Stock": prod.minimum_stock,
                "Stock Status": stock_status,
                f"Units Sold ({lookback_days}d)": sold_units,
                "Avg Daily Sales": avg_daily,
                "Days of Stock Left": days_left,
                "Reorder Point": reorder_point,
                "Target Stock": target_stock,
                "Suggested Order Qty": suggested_qty,
                "Unit Purchase Price": prod.purchase_price,
                "Est. Reorder Cost": round(suggested_qty * prod.purchase_price, 2),
                "Urgency": urgency,
                "Reason": reason,
            }
        )

    if not records:
        return pd.DataFrame(columns=columns)

    records.sort(
        key=lambda r: (
            urgency_rank.get(r["Urgency"], 99),
            -r["Suggested Order Qty"],
            r["Product Name"].lower(),
        )
    )
    return pd.DataFrame(records, columns=columns)
