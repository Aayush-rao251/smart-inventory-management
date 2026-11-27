"""Dashboard page displaying KPIs, alerts summary, and interactive charts."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.config import CURRENCY_SYMBOL
from src.services.analytics_service import (
    get_category_sales_summary,
    get_category_stock_summary,
    get_dashboard_metrics,
    get_top_products_summary,
)
from src.services.inventory_service import get_inventory_alerts
from src.services.sales_service import get_date_wise_sales_report
from src.services.seed_service import seed_sample_data
from src.ui.styles import format_currency


def render_dashboard_page() -> None:
    """Render the executive overview dashboard."""
    st.title("Retail Inventory & Sales Dashboard")
    st.caption("Live overview of stock valuation, sales performance, gross profit, and operational alerts.")

    metrics = get_dashboard_metrics()

    if metrics["total_products"] == 0 and metrics["total_transactions"] == 0:
        st.info(
            "Your inventory database is currently empty. Add products in **Inventory Management** "
            "or load the built-in demonstration dataset below."
        )
        if st.button("Load Sample Demonstration Data", type="primary"):
            prod_count, sale_count = seed_sample_data(reset_existing=True)
            st.success(f"Loaded {prod_count} sample products and {sale_count} sales transactions.")
            st.rerun()
        return

    # Row 1: Core financial & inventory KPIs
    col1, col2, col3, col4 = st.columns(4)
    col1.metric(
        "Total Products",
        f"{metrics['total_products']:,}",
        delta=f"{metrics['total_units']:,} units in stock",
        delta_color="off",
    )
    col2.metric(
        "Stock Value (Cost)",
        format_currency(metrics["stock_cost_value"]),
        delta=f"Retail: {format_currency(metrics['stock_retail_value'])}",
        delta_color="off",
    )
    col3.metric(
        "Total Sales Revenue",
        format_currency(metrics["total_revenue"]),
        delta=f"{metrics['total_transactions']:,} transactions ({metrics['total_units_sold']:,} units)",
        delta_color="off",
    )
    col4.metric(
        "Gross Profit",
        format_currency(metrics["total_gross_profit"]),
        delta=f"{metrics['gross_margin_pct']:.1f}% margin",
        delta_color="normal" if metrics["total_gross_profit"] >= 0 else "inverse",
    )

    # Row 2: Alert summary KPIs
    a1, a2, a3, a4 = st.columns(4)
    a1.metric(
        "Low / Out of Stock",
        metrics["low_stock_count"],
        delta=f"{metrics['out_of_stock_count']} out of stock",
        delta_color="inverse" if metrics["low_stock_count"] > 0 else "off",
    )
    a2.metric(
        "Expired Products",
        metrics["expired_count"],
        delta="Action required" if metrics["expired_count"] > 0 else "None expired",
        delta_color="inverse" if metrics["expired_count"] > 0 else "off",
    )
    a3.metric(
        "Expiring <= 7 Days",
        metrics["expiring_7_days_count"],
        delta="Urgent shelf check" if metrics["expiring_7_days_count"] > 0 else "All clear",
        delta_color="inverse" if metrics["expiring_7_days_count"] > 0 else "off",
    )
    a4.metric(
        "Expiring <= 30 Days",
        metrics["expiring_30_days_count"],
        delta="Upcoming window",
        delta_color="off",
    )

    st.divider()

    # Charts Row 1
    chart_left, chart_right = st.columns(2)

    with chart_left:
        st.subheader("Daily Sales, Cost & Gross Profit")
        daily_df = get_date_wise_sales_report()
        if daily_df.empty:
            st.info("Record sales to view daily revenue and profit trends.")
        else:
            daily_sorted = daily_df.sort_values("Date")
            fig = go.Figure()
            fig.add_trace(
                go.Bar(
                    x=daily_sorted["Date"],
                    y=daily_sorted["Revenue"],
                    name="Revenue",
                    marker_color="#2563eb",
                )
            )
            fig.add_trace(
                go.Bar(
                    x=daily_sorted["Date"],
                    y=daily_sorted["Cost"],
                    name="Cost",
                    marker_color="#94a3b8",
                )
            )
            fig.add_trace(
                go.Scatter(
                    x=daily_sorted["Date"],
                    y=daily_sorted["Gross Profit"],
                    name="Gross Profit",
                    mode="lines+markers",
                    line=dict(color="#16a34a", width=2.5),
                )
            )
            fig.update_layout(
                barmode="group",
                height=360,
                margin=dict(l=10, r=10, t=20, b=10),
                yaxis_title=f"Amount ({CURRENCY_SYMBOL})",
                xaxis_title="Date",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            )
            st.plotly_chart(fig, use_container_width=True)

    with chart_right:
        st.subheader("Stock Value by Category")
        cat_stock_df = get_category_stock_summary()
        if cat_stock_df.empty:
            st.info("Add products to view stock valuation by category.")
        else:
            melted = cat_stock_df.melt(
                id_vars=["Category"],
                value_vars=["Stock Value (Cost)", "Stock Value (Retail)"],
                var_name="Valuation Basis",
                value_name="Value",
            )
            fig_stock = px.bar(
                melted,
                x="Category",
                y="Value",
                color="Valuation Basis",
                barmode="group",
                color_discrete_map={
                    "Stock Value (Cost)": "#475569",
                    "Stock Value (Retail)": "#0ea5e9",
                },
            )
            fig_stock.update_layout(
                height=360,
                margin=dict(l=10, r=10, t=20, b=10),
                yaxis_title=f"Value ({CURRENCY_SYMBOL})",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            )
            st.plotly_chart(fig_stock, use_container_width=True)

    # Charts Row 2
    row2_left, row2_right = st.columns(2)

    with row2_left:
        st.subheader("Top Selling Products by Revenue")
        top_df = get_top_products_summary(limit=8)
        if top_df.empty:
            st.info("No sales recorded yet.")
        else:
            top_sorted = top_df.sort_values("Revenue", ascending=True)
            fig_top = px.bar(
                top_sorted,
                x="Revenue",
                y="Product Name",
                color="Gross Profit",
                orientation="h",
                color_continuous_scale="Tealgrn",
                hover_data=["Units Sold", "Category"],
            )
            fig_top.update_layout(
                height=340,
                margin=dict(l=10, r=10, t=20, b=10),
                xaxis_title=f"Revenue ({CURRENCY_SYMBOL})",
                yaxis_title="",
            )
            st.plotly_chart(fig_top, use_container_width=True)

    with row2_right:
        st.subheader("Revenue Share by Category")
        cat_sales_df = get_category_sales_summary()
        if cat_sales_df.empty:
            st.info("No category sales recorded yet.")
        else:
            fig_pie = px.pie(
                cat_sales_df,
                names="Category",
                values="Revenue",
                hole=0.45,
            )
            fig_pie.update_layout(
                height=340,
                margin=dict(l=10, r=10, t=20, b=10),
            )
            st.plotly_chart(fig_pie, use_container_width=True)

    # Active Alerts Snapshot
    st.divider()
    st.subheader("Active Attention Items")
    alerts = get_inventory_alerts()
    tab_low, tab_exp, tab_7d, tab_30d = st.tabs(
        [
            f"Low / Out of Stock ({len(alerts['low_stock'])})",
            f"Expired ({len(alerts['expired'])})",
            f"Expiring <= 7d ({len(alerts['expiring_7_days'])})",
            f"Expiring <= 30d ({len(alerts['expiring_30_days'])})",
        ]
    )

    with tab_low:
        if alerts["low_stock"]:
            df_low = pd.DataFrame(alerts["low_stock"])[
                ["name", "category", "quantity", "minimum_stock", "stock_status", "supplier"]
            ].rename(
                columns={
                    "name": "Product",
                    "category": "Category",
                    "quantity": "Current Qty",
                    "minimum_stock": "Min Stock",
                    "stock_status": "Status",
                    "supplier": "Supplier",
                }
            )
            st.dataframe(df_low, use_container_width=True, hide_index=True)
        else:
            st.success("All products are above their minimum stock thresholds.")

    with tab_exp:
        if alerts["expired"]:
            df_exp = pd.DataFrame(alerts["expired"])[
                ["name", "category", "quantity", "expiry_date", "days_left", "supplier"]
            ].rename(
                columns={
                    "name": "Product",
                    "category": "Category",
                    "quantity": "Qty",
                    "expiry_date": "Expiry Date",
                    "days_left": "Days Overdue",
                    "supplier": "Supplier",
                }
            )
            st.dataframe(df_exp, use_container_width=True, hide_index=True)
        else:
            st.success("No expired products in inventory.")

    with tab_7d:
        if alerts["expiring_7_days"]:
            df_7 = pd.DataFrame(alerts["expiring_7_days"])[
                ["name", "category", "quantity", "expiry_date", "days_left", "supplier"]
            ].rename(
                columns={
                    "name": "Product",
                    "category": "Category",
                    "quantity": "Qty",
                    "expiry_date": "Expiry Date",
                    "days_left": "Days Left",
                    "supplier": "Supplier",
                }
            )
            st.dataframe(df_7, use_container_width=True, hide_index=True)
        else:
            st.success("No products expiring within 7 days.")

    with tab_30d:
        if alerts["expiring_30_days"]:
            df_30 = pd.DataFrame(alerts["expiring_30_days"])[
                ["name", "category", "quantity", "expiry_date", "days_left", "supplier"]
            ].rename(
                columns={
                    "name": "Product",
                    "category": "Category",
                    "quantity": "Qty",
                    "expiry_date": "Expiry Date",
                    "days_left": "Days Left",
                    "supplier": "Supplier",
                }
            )
            st.dataframe(df_30, use_container_width=True, hide_index=True)
        else:
            st.success("No products expiring between 8 and 30 days.")
