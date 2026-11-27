"""Main Streamlit entrypoint for the Smart Inventory Management System."""

from __future__ import annotations

import streamlit as st

from src.config import DEFAULT_DB_PATH
from src.database import init_db
from src.services.inventory_service import get_inventory_alerts
from src.services.seed_service import clear_database, ensure_sample_data_if_empty, seed_sample_data
from src.ui.alerts_reorder_page import render_alerts_reorder_page
from src.ui.dashboard_page import render_dashboard_page
from src.ui.inventory_page import render_inventory_page
from src.ui.sales_page import render_sales_page
from src.ui.styles import inject_custom_styles


def _bootstrap_database() -> None:
    """Initialize SQLite schema and auto-seed demo data only on brand-new DB creation."""
    is_new_db = not DEFAULT_DB_PATH.exists()
    init_db()
    if is_new_db and not st.session_state.get("bootstrapped_once", False):
        ensure_sample_data_if_empty()
    st.session_state["bootstrapped_once"] = True


def main() -> None:
    st.set_page_config(
        page_title="Smart Inventory Management",
        page_icon="🛒",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_custom_styles()
    _bootstrap_database()

    with st.sidebar:
        st.title("Smart Inventory")
        st.caption("Small Retail Shop Management")

        page = st.radio(
            "Navigation",
            options=[
                "Dashboard",
                "Inventory Management",
                "Sales & Reports",
                "Alerts & Reorder",
            ],
            key="nav_page",
        )

        st.divider()
        alerts = get_inventory_alerts()
        st.markdown("**Live Alert Summary**")
        st.write(f"- Low / Out of Stock: **{len(alerts['low_stock'])}**")
        st.write(f"- Expired: **{len(alerts['expired'])}**")
        st.write(f"- Expiring <= 7 days: **{len(alerts['expiring_7_days'])}**")
        st.write(f"- Expiring <= 30 days: **{len(alerts['expiring_30_days'])}**")

        st.divider()
        st.markdown("**Sample Data & Reset**")
        if st.button("Load / Reset Sample Data", use_container_width=True):
            prod_count, sale_count = seed_sample_data(reset_existing=True)
            st.session_state["sale_cart"] = []
            st.success(f"Loaded {prod_count} products and {sale_count} sales.")
            st.rerun()

        confirm_clear = st.checkbox("Confirm clear all data", key="sidebar_confirm_clear")
        if st.button("Clear All Data", disabled=not confirm_clear, use_container_width=True):
            clear_database()
            st.session_state["sale_cart"] = []
            st.warning("All products and sales cleared.")
            st.rerun()

    if page == "Dashboard":
        render_dashboard_page()
    elif page == "Inventory Management":
        render_inventory_page()
    elif page == "Sales & Reports":
        render_sales_page()
    elif page == "Alerts & Reorder":
        render_alerts_reorder_page()


if __name__ == "__main__":
    main()
