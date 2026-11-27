"""Alerts & Smart Reorder Suggestions page: stock alerts, expiry tiers, and replenishment."""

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
from src.ui.styles import (
    ACCENT_EMERALD,
    COLOR_DANGER,
    COLOR_WARNING,
    apply_dark_plotly_theme,
    format_currency,
    render_kpi_card,
    render_page_header,
    render_section_header,
)

_PRIORITY_BADGE_MAP = {
    "Critical": "✕ Critical",
    "High": "▲ High",
    "Monitor": "● Monitor",
}


def render_alerts_reorder_page() -> None:
    """Render low-stock notifications, expiry alerts, and demand-based reorder suggestions."""
    alerts = get_inventory_alerts()
    out_cnt = len(alerts["out_of_stock"])
    low_cnt = len(alerts["low_stock"])
    exp_cnt = len(alerts["expired"])
    exp7_cnt = len(alerts["expiring_7_days"])
    exp30_cnt = len(alerts["expiring_30_days"])
    total_attention = low_cnt + exp_cnt + exp7_cnt + exp30_cnt

    render_page_header(
        "Alerts & Smart Reorder",
        "Proactive low-stock warnings, expiry tracking, and demand-driven purchase recommendations.",
        badge_label=f"{total_attention} Flagged Items" if total_attention else "All Clear",
    )

    # Top Priority Status Cards
    s1, s2, s3, s4 = st.columns(4)
    with s1:
        render_kpi_card(
            "Out of Stock (Critical)",
            f"{out_cnt:,}",
            "Immediate restock needed" if out_cnt else "No zero-stock SKUs",
            icon="alert",
            tone="danger" if out_cnt else "emerald",
        )
    with s2:
        render_kpi_card(
            "Low Stock Items",
            f"{low_cnt:,}",
            "At or below minimum threshold",
            icon="package",
            tone="warning" if low_cnt else "emerald",
        )
    with s3:
        render_kpi_card(
            "Expired Products",
            f"{exp_cnt:,}",
            "Remove from retail shelf" if exp_cnt else "Zero expired SKUs",
            icon="clock",
            tone="danger" if exp_cnt else "emerald",
        )
    with s4:
        render_kpi_card(
            "Expiring <= 7 Days",
            f"{exp7_cnt:,}",
            f"{exp30_cnt} additional within 8–30 days",
            icon="clock",
            tone="warning" if exp7_cnt else "emerald",
        )

    st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)

    tab_stock, tab_expiry, tab_reorder = st.tabs(
        [
            f"Low-Stock Alerts ({low_cnt})",
            f"Expiry Alerts ({exp_cnt + exp7_cnt + exp30_cnt})",
            "Reorder Suggestions",
        ]
    )

    with tab_stock:
        render_section_header(
            "Low-Stock & Out-of-Stock Notifications",
            "Products whose current stock has reached or fallen below minimum threshold",
        )
        if not alerts["low_stock"]:
            st.success("All products currently meet or exceed their minimum stock thresholds.")
        else:
            df_low = pd.DataFrame(alerts["low_stock"])
            df_low["Shortfall"] = df_low["minimum_stock"] - df_low["quantity"]
            df_low["Priority"] = df_low["quantity"].apply(
                lambda q: "✕ Critical" if q == 0 else "▲ High"
            )
            display_df = df_low[
                ["id", "Priority", "name", "category", "quantity", "minimum_stock", "Shortfall", "stock_status", "supplier"]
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
        render_section_header(
            "Product Expiry Monitoring",
            "Categorized into expired stock, urgent 7-day clearance, and 30-day watch window",
        )

        with st.container(border=True):
            st.markdown(
                f'<span class="saas-badge badge-danger">Expired ({exp_cnt}) — Remove from Shelf</span>',
                unsafe_allow_html=True,
            )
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

        with st.container(border=True):
            st.markdown(
                f'<span class="saas-badge badge-warning">Expiring Within 7 Days ({exp7_cnt}) — Urgent Clearance</span>',
                unsafe_allow_html=True,
            )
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

        with st.container(border=True):
            st.markdown(
                f'<span class="saas-badge badge-emerald">Expiring Within 30 Days ({exp30_cnt}) — Monitor</span>',
                unsafe_allow_html=True,
            )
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
        with st.container(border=True):
            render_section_header(
                "Reorder Parameters & Demand Window",
                "Tune lookback horizon, supplier lead time, and desired stock coverage",
            )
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

        with st.expander("Modeling Assumptions & Formula", expanded=False):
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
            total_units_order = int(actionable["Suggested Order Qty"].sum()) if not actionable.empty else 0
            est_spend = float(actionable["Est. Reorder Cost"].sum()) if not actionable.empty else 0.0
            critical_cnt = int((reorder_df["Urgency"] == "Critical").sum())

            k1, k2, k3 = st.columns(3)
            with k1:
                render_kpi_card("Products Flagged", f"{len(reorder_df):,}", f"{critical_cnt} critical priority", icon="alert", tone="danger" if critical_cnt else "warning")
            with k2:
                render_kpi_card("Suggested Order Units", f"{total_units_order:,}", "Total replenishment quantity", icon="package", tone="emerald")
            with k3:
                render_kpi_card("Estimated Reorder Spend", format_currency(est_spend), "At current unit purchase price", icon="vault", tone="emerald")

            st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)

            display_reorder = reorder_df.copy()
            display_reorder["Urgency"] = display_reorder["Urgency"].map(
                lambda u: _PRIORITY_BADGE_MAP.get(u, u)
            )
            st.dataframe(
                display_reorder,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Product ID": st.column_config.NumberColumn(width="small"),
                    "Unit Purchase Price": st.column_config.NumberColumn(format=f"{CURRENCY_SYMBOL}%.2f"),
                    "Est. Reorder Cost": st.column_config.NumberColumn(format=f"{CURRENCY_SYMBOL}%.2f"),
                },
            )

            st.download_button(
                label="Export Reorder Suggestions (CSV)",
                data=reorder_df.to_csv(index=False).encode("utf-8"),
                file_name=f"reorder_suggestions_{date.today().isoformat()}.csv",
                mime="text/csv",
            )

            if not actionable.empty:
                with st.container(border=True):
                    render_section_header("Suggested Replenishment Quantities by Priority")
                    fig_reorder = px.bar(
                        actionable.sort_values("Suggested Order Qty", ascending=True),
                        x="Suggested Order Qty",
                        y="Product Name",
                        color="Urgency",
                        orientation="h",
                        hover_data=["Supplier", "Est. Reorder Cost", "Avg Daily Sales"],
                        color_discrete_map={
                            "Critical": COLOR_DANGER,
                            "High": COLOR_WARNING,
                            "Monitor": ACCENT_EMERALD,
                        },
                    )
                    apply_dark_plotly_theme(
                        fig_reorder,
                        height=max(320, len(actionable) * 34),
                        xaxis_title="Units to Order",
                    )
                    st.plotly_chart(fig_reorder, use_container_width=True)
