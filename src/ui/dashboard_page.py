"""Executive SaaS Dashboard page: KPI cards, dark-themed Plotly charts, and recent activity."""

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
from src.services.sales_service import get_date_wise_sales_report, list_sales, sales_to_dataframe
from src.services.seed_service import seed_sample_data
from src.ui.styles import (
    ACCENT_EMERALD,
    ACCENT_MINT,
    COLOR_SLATE,
    PLOTLY_PALETTE,
    apply_dark_plotly_theme,
    format_currency,
    render_kpi_card,
    render_page_header,
    render_section_header,
)


def render_dashboard_page() -> None:
    """Render the dark emerald executive overview dashboard."""
    metrics = get_dashboard_metrics()
    badge_text = (
        f"{metrics['total_alerts_count']} Active Alerts"
        if metrics["total_alerts_count"] > 0
        else "Inventory Healthy"
    )
    render_page_header(
        "Executive Overview",
        "Real-time retail inventory valuation, sales performance, gross margin, and stock health.",
        badge_label=badge_text,
    )

    if metrics["total_products"] == 0 and metrics["total_transactions"] == 0:
        st.info(
            "Your inventory database is currently empty. Add products in **Inventory** "
            "or load the built-in demonstration dataset below."
        )
        if st.button("Load Sample Demonstration Data", type="primary"):
            prod_count, sale_count = seed_sample_data(reset_existing=True)
            st.success(f"Loaded {prod_count} sample products and {sale_count} sales transactions.")
            st.rerun()
        return

    # Primary Four KPI Cards
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card(
            "Total Products",
            f"{metrics['total_products']:,}",
            f"{metrics['total_units']:,} units currently on hand",
            icon="package",
            tone="emerald",
        )
    with k2:
        render_kpi_card(
            "Total Inventory Value",
            format_currency(metrics["stock_cost_value"]),
            f"Retail value {format_currency(metrics['stock_retail_value'])}",
            icon="vault",
            tone="emerald",
        )
    with k3:
        render_kpi_card(
            "Total Sales / Revenue",
            format_currency(metrics["total_revenue"]),
            f"Profit {format_currency(metrics['total_gross_profit'])} · {metrics['gross_margin_pct']:.1f}% margin",
            icon="trending",
            tone="emerald" if metrics["total_gross_profit"] >= 0 else "danger",
        )
    with k4:
        low_tone = "danger" if metrics["out_of_stock_count"] > 0 else ("warning" if metrics["low_stock_count"] > 0 else "emerald")
        low_sub = (
            f"{metrics['out_of_stock_count']} out of stock · {metrics['expired_count']} expired"
            if metrics["low_stock_count"] > 0 or metrics["expired_count"] > 0
            else "All products above minimum threshold"
        )
        render_kpi_card(
            "Low Stock Items",
            f"{metrics['low_stock_count']:,}",
            low_sub,
            icon="alert",
            tone=low_tone,
        )

    # Compact Secondary Operational Strip
    st.markdown(
        f"""
        <div class="mini-stat-strip">
            <div class="mini-stat">
                <span class="mini-stat-label">Transactions</span>
                <span class="mini-stat-val">{metrics['total_transactions']:,} ({metrics['total_units_sold']:,} units)</span>
            </div>
            <div class="mini-stat">
                <span class="mini-stat-label">Expired Items</span>
                <span class="mini-stat-val" style="color:{'#EF4444' if metrics['expired_count'] else '#34D399'};">{metrics['expired_count']}</span>
            </div>
            <div class="mini-stat">
                <span class="mini-stat-label">Expiring &le; 7 Days</span>
                <span class="mini-stat-val" style="color:{'#F59E0B' if metrics['expiring_7_days_count'] else '#34D399'};">{metrics['expiring_7_days_count']}</span>
            </div>
            <div class="mini-stat">
                <span class="mini-stat-label">Expiring &le; 30 Days</span>
                <span class="mini-stat-val" style="color:#D6DDD9;">{metrics['expiring_30_days_count']}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Row 1: Sales & Revenue Trend + Inventory Distribution
    chart_left, chart_right = st.columns(2)

    with chart_left:
        with st.container(border=True):
            render_section_header(
                "Sales & Revenue Trend",
                "Daily revenue, cost of goods sold, and gross profit trajectory",
            )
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
                        marker_color=ACCENT_EMERALD,
                        marker_line_width=0,
                    )
                )
                fig.add_trace(
                    go.Bar(
                        x=daily_sorted["Date"],
                        y=daily_sorted["Cost"],
                        name="Cost",
                        marker_color=COLOR_SLATE,
                        marker_line_width=0,
                    )
                )
                fig.add_trace(
                    go.Scatter(
                        x=daily_sorted["Date"],
                        y=daily_sorted["Gross Profit"],
                        name="Gross Profit",
                        mode="lines+markers",
                        line=dict(color=ACCENT_MINT, width=2.5),
                        marker=dict(size=6, color=ACCENT_MINT),
                    )
                )
                fig.update_layout(barmode="group")
                apply_dark_plotly_theme(
                    fig,
                    height=340,
                    xaxis_title="Date",
                    yaxis_title=f"Amount ({CURRENCY_SYMBOL})",
                )
                st.plotly_chart(fig, use_container_width=True)

    with chart_right:
        with st.container(border=True):
            render_section_header(
                "Inventory Distribution by Category",
                "Stock valuation at purchase cost vs. potential retail value",
            )
            cat_stock_df = get_category_stock_summary()
            if cat_stock_df.empty:
                st.info("Add products to view inventory distribution by category.")
            else:
                melted = cat_stock_df.melt(
                    id_vars=["Category"],
                    value_vars=["Stock Value (Cost)", "Stock Value (Retail)"],
                    var_name="Basis",
                    value_name="Value",
                )
                fig_stock = px.bar(
                    melted,
                    x="Category",
                    y="Value",
                    color="Basis",
                    barmode="group",
                    color_discrete_map={
                        "Stock Value (Cost)": COLOR_SLATE,
                        "Stock Value (Retail)": ACCENT_EMERALD,
                    },
                )
                apply_dark_plotly_theme(
                    fig_stock,
                    height=340,
                    yaxis_title=f"Value ({CURRENCY_SYMBOL})",
                )
                st.plotly_chart(fig_stock, use_container_width=True)

    # Row 2: Top Products & Category Revenue Share
    row2_left, row2_right = st.columns(2)

    with row2_left:
        with st.container(border=True):
            render_section_header(
                "Top Selling Products",
                "Highest revenue contributors colored by gross profit",
            )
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
                    color_continuous_scale=[[0.0, "#1E3A2F"], [0.5, "#10B981"], [1.0, "#6EE7B7"]],
                    hover_data=["Units Sold", "Category"],
                )
                apply_dark_plotly_theme(
                    fig_top,
                    height=330,
                    xaxis_title=f"Revenue ({CURRENCY_SYMBOL})",
                    show_legend=False,
                )
                st.plotly_chart(fig_top, use_container_width=True)

    with row2_right:
        with st.container(border=True):
            render_section_header(
                "Revenue Share by Category",
                "Proportional contribution across retail categories",
            )
            cat_sales_df = get_category_sales_summary()
            if cat_sales_df.empty:
                st.info("No category sales recorded yet.")
            else:
                fig_pie = px.pie(
                    cat_sales_df,
                    names="Category",
                    values="Revenue",
                    hole=0.52,
                    color_discrete_sequence=PLOTLY_PALETTE,
                )
                fig_pie.update_traces(
                    textposition="inside",
                    textinfo="percent",
                    marker=dict(line=dict(color="#0B0F0E", width=2)),
                )
                apply_dark_plotly_theme(fig_pie, height=330)
                st.plotly_chart(fig_pie, use_container_width=True)

    # Row 3: Recent Sales Activity & Active Attention Items
    recent_col, alerts_col = st.columns([1.05, 1.15])

    with recent_col:
        with st.container(border=True):
            render_section_header(
                "Recent Sales Activity",
                "Latest checkout transactions recorded in SQLite",
            )
            recent_sales = list_sales()[:8]
            if not recent_sales:
                st.info("No recent sales transactions yet.")
            else:
                recent_df = sales_to_dataframe(recent_sales)[
                    ["Product Name", "Quantity Sold", "Total Revenue", "Gross Profit", "Sold At"]
                ].rename(
                    columns={
                        "Product Name": "Product",
                        "Quantity Sold": "Qty",
                        "Total Revenue": "Revenue",
                        "Gross Profit": "Profit",
                        "Sold At": "Timestamp",
                    }
                )
                st.dataframe(
                    recent_df,
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "Revenue": st.column_config.NumberColumn(format=f"{CURRENCY_SYMBOL}%.2f"),
                        "Profit": st.column_config.NumberColumn(format=f"{CURRENCY_SYMBOL}%.2f"),
                    },
                )

    with alerts_col:
        with st.container(border=True):
            render_section_header(
                "Active Attention Items",
                "Items requiring replenishment or shelf rotation",
            )
            alerts = get_inventory_alerts()
            tab_low, tab_exp, tab_7d, tab_30d = st.tabs(
                [
                    f"Low Stock ({len(alerts['low_stock'])})",
                    f"Expired ({len(alerts['expired'])})",
                    f"<= 7d ({len(alerts['expiring_7_days'])})",
                    f"<= 30d ({len(alerts['expiring_30_days'])})",
                ]
            )

            with tab_low:
                if alerts["low_stock"]:
                    df_low = pd.DataFrame(alerts["low_stock"])[
                        ["name", "quantity", "minimum_stock", "stock_status", "supplier"]
                    ].rename(
                        columns={
                            "name": "Product",
                            "quantity": "Qty",
                            "minimum_stock": "Min",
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
                        ["name", "quantity", "expiry_date", "days_left", "supplier"]
                    ].rename(
                        columns={
                            "name": "Product",
                            "quantity": "Qty",
                            "expiry_date": "Expiry",
                            "days_left": "Days",
                            "supplier": "Supplier",
                        }
                    )
                    st.dataframe(df_exp, use_container_width=True, hide_index=True)
                else:
                    st.success("No expired products in inventory.")

            with tab_7d:
                if alerts["expiring_7_days"]:
                    df_7 = pd.DataFrame(alerts["expiring_7_days"])[
                        ["name", "quantity", "expiry_date", "days_left", "supplier"]
                    ].rename(
                        columns={
                            "name": "Product",
                            "quantity": "Qty",
                            "expiry_date": "Expiry",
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
                        ["name", "quantity", "expiry_date", "days_left", "supplier"]
                    ].rename(
                        columns={
                            "name": "Product",
                            "quantity": "Qty",
                            "expiry_date": "Expiry",
                            "days_left": "Days Left",
                            "supplier": "Supplier",
                        }
                    )
                    st.dataframe(df_30, use_container_width=True, hide_index=True)
                else:
                    st.success("No products expiring between 8 and 30 days.")
