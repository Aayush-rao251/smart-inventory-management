"""Alerts & Smart Reorder Suggestions page."""

from __future__ import annotations

from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st

from src.config import (
    CURRENCY_SYMBOL,
    DEFAULT_COVERAGE_DAYS,
    DEFAULT_LEAD_TIME_DAYS,
    DEFAULT_LOOKBACK_DAYS,
)
from src.services.analytics_service import (
    compute_reorder_suggestions,
    get_reorder_assumptions,
)
from src.services.inventory_service import get_inventory_alerts
from src.ui.styles import format_currency


def render_alerts_reorder_page() -> None:
    """Render low-stock notifications, expiry alerts, and demand-based reorder suggestions."""
    st.title("Alerts & Smart Reorder Suggestions")
    st.caption("Monitor low-stock items, upcoming expirations, and data-driven purchase recommendations.")

    alerts = get_inventory_alerts()

    tab_stock, tab_expiry, tab_reorder = st.tabs(
        [
            f"Low-Stock Alerts ({len(alerts['low_stock'])})",
            f"Expiry Alerts ({len(alerts['expired']) + len(alerts['expiring_7_days']) + len(alerts['expiring_30_days'])})",
            "Reorder Suggestions",
        ]
    )

    with tab_stock:
        st.subheader("Low-Stock & Out-of-Stock Notifications")
        if not alerts["low_stock"]:
            st.success("All products currently meet or exceed their minimum stock thresholds.")
        else:
            df_low = pd.DataFrame(alerts["low_stock"])
            df_low["Shortfall"] = df_low["minimum_stock"] - df_low["quantity"]
            display_df = df_low[
                ["id", "name", "category", "quantity", "minimum_stock", "Shortfall", "stock_status", "supplier"]
            ].rename(
                columns={
                    "id": "ID",
                    "name": "Product Name",
                    "category": "Category",
                    "quantity": "Current Stock",
                    "minimum_stock": "Minimum Stock",
                    "stock_status": "Status",
                    "supplier": "Supplier",
                }
            )
            st.dataframe(display_df, use_container_width=True, hide_index=True)

    with tab_expiry:
        st.subheader("Product Expiry Monitoring")
        e1, e2, e3 = st.columns(3)
        e1.metric("Expired", len(alerts["expired"]))
        e2.metric("Expiring Within 7 Days", len(alerts["expiring_7_days"]))
        e3.metric("Expiring Within 30 Days", len(alerts["expiring_30_days"]))

        st.markdown("#### Expired Items (Remove from Shelf)")
        if alerts["expired"]:
            df_exp = pd.DataFrame(alerts["expired"])[
                ["id", "name", "category", "quantity", "expiry_date", "days_left", "supplier"]
            ].rename(
                columns={
                    "id": "ID",
                    "name": "Product Name",
                    "category": "Category",
                    "quantity": "Quantity",
                    "expiry_date": "Expiry Date",
                    "days_left": "Days Relative to Today",
                    "supplier": "Supplier",
                }
            )
            st.dataframe(df_exp, use_container_width=True, hide_index=True)
        else:
            st.success("No expired products found.")

        st.markdown("#### Expiring Within 7 Days (Urgent Discount / Clearance)")
        if alerts["expiring_7_days"]:
            df_7 = pd.DataFrame(alerts["expiring_7_days"])[
                ["id", "name", "category", "quantity", "expiry_date", "days_left", "supplier"]
            ].rename(
                columns={
                    "id": "ID",
                    "name": "Product Name",
                    "category": "Category",
                    "quantity": "Quantity",
                    "expiry_date": "Expiry Date",
                    "days_left": "Days Left",
                    "supplier": "Supplier",
                }
            )
            st.dataframe(df_7, use_container_width=True, hide_index=True)
        else:
            st.info("No items expiring within the next 7 days.")

        st.markdown("#### Expiring Within 30 Days (8–30 Days)")
        if alerts["expiring_30_days"]:
            df_30 = pd.DataFrame(alerts["expiring_30_days"])[
                ["id", "name", "category", "quantity", "expiry_date", "days_left", "supplier"]
            ].rename(
                columns={
                    "id": "ID",
                    "name": "Product Name",
                    "category": "Category",
                    "quantity": "Quantity",
                    "expiry_date": "Expiry Date",
                    "days_left": "Days Left",
                    "supplier": "Supplier",
                }
            )
            st.dataframe(df_30, use_container_width=True, hide_index=True)
        else:
            st.info("No items expiring in the 8–30 day window.")

    with tab_reorder:
        st.subheader("Demand-Based Reorder Suggestions")
        p1, p2, p3 = st.columns(3)
        lookback_days = p1.slider(
            "Historical Sales Window (days)",
            min_value=7,
            max_value=90,
            value=DEFAULT_LOOKBACK_DAYS,
            step=1,
        )
        lead_time_days = p2.slider(
            "Supplier Lead Time (days)",
            min_value=1,
            max_value=30,
            value=DEFAULT_LEAD_TIME_DAYS,
            step=1,
        )
        coverage_days = p3.slider(
            "Target Stock Coverage (days)",
            min_value=7,
            max_value=60,
            value=DEFAULT_COVERAGE_DAYS,
            step=1,
        )

        with st.expander("Modeling Assumptions & Formula", expanded=True):
            for idx, assumption in enumerate(
                get_reorder_assumptions(lookback_days, lead_time_days, coverage_days),
                start=1,
            ):
                st.markdown(f"{idx}. {assumption}")

        reorder_df = compute_reorder_suggestions(
            lookback_days=lookback_days,
            lead_time_days=lead_time_days,
            coverage_days=coverage_days,
        )

        if reorder_df.empty:
            st.success("No products currently require reordering under these parameters.")
        else:
            actionable = reorder_df[reorder_df["Suggested Order Qty"] > 0]
            k1, k2, k3 = st.columns(3)
            k1.metric("Products Flagged", len(reorder_df))
            k2.metric(
                "Total Suggested Units",
                int(actionable["Suggested Order Qty"].sum()) if not actionable.empty else 0,
            )
            k3.metric(
                "Estimated Reorder Cost",
                format_currency(float(actionable["Est. Reorder Cost"].sum()))
                if not actionable.empty
                else format_currency(0.0),
            )

            st.dataframe(reorder_df, use_container_width=True, hide_index=True)
            st.download_button(
                label="Export Reorder Suggestions (CSV)",
                data=reorder_df.to_csv(index=False).encode("utf-8"),
                file_name=f"reorder_suggestions_{date.today().isoformat()}.csv",
                mime="text/csv",
            )

            if not actionable.empty:
                fig_reorder = px.bar(
                    actionable.sort_values("Suggested Order Qty", ascending=True),
                    x="Suggested Order Qty",
                    y="Product Name",
                    color="Urgency",
                    orientation="h",
                    hover_data=["Supplier", "Est. Reorder Cost", "Avg Daily Sales"],
                    color_discrete_map={
                        "Critical": "#ef4444",
                        "High": "#f59e0b",
                        "Monitor": "#3b82f6",
                    },
                    title="Suggested Replenishment Quantities",
                )
                fig_reorder.update_layout(
                    height=max(320, len(actionable) * 34),
                    yaxis_title="",
                    xaxis_title="Units to Order",
                )
                st.plotly_chart(fig_reorder, use_container_width=True)
