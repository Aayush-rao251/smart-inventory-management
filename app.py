"""Main Streamlit entrypoint for INVENTORY PRO (Smart Inventory Management System)."""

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

_NAV_OPTIONS = [
    "Dashboard",
    "Inventory Management",
    "Sales & Reports",
    "Alerts & Reorder",
]

_NAV_DISPLAY = {
    "Dashboard": "◫   Dashboard",
    "Inventory Management": "◰   Inventory",
    "Sales & Reports": "◈   Sales & Reports",
    "Alerts & Reorder": "◬   Alerts & Reorder",
}


def _bootstrap_database() -> None:
    """Initialize SQLite schema and auto-seed demo data only on brand-new DB creation."""
    is_new_db = not DEFAULT_DB_PATH.exists()
    init_db()
    if is_new_db and not st.session_state.get("bootstrapped_once", False):
        ensure_sample_data_if_empty()
    st.session_state["bootstrapped_once"] = True


def main() -> None:
    st.set_page_config(
        page_title="INVENTORY PRO · Smart Inventory Management",
        page_icon="◈",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_custom_styles()
    _bootstrap_database()

    with st.sidebar:
        st.markdown(
            """
            <div class="sidebar-brand">
                <div class="sidebar-logo">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor"
                         stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                        <path d="M16.5 9.4 7.55 4.24"/>
                        <path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/>
                        <polyline points="3.29 7 12 12 20.71 7"/>
                        <line x1="12" y1="22" x2="12" y2="12"/>
                    </svg>
                </div>
                <div>
                    <div class="sidebar-brand-title">INVENTORY PRO</div>
                    <div class="sidebar-brand-sub">Smart Inventory Management</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown('<div class="sidebar-section-label">Workspace</div>', unsafe_allow_html=True)
        page = st.radio(
            "Navigation",
            options=_NAV_OPTIONS,
            format_func=lambda opt: _NAV_DISPLAY.get(opt, opt),
            key="nav_page",
            label_visibility="collapsed",
        )

        st.markdown('<div class="sidebar-section-label" style="margin-top:1.1rem;">Live Alerts</div>', unsafe_allow_html=True)
        alerts = get_inventory_alerts()
        low_count = len(alerts["low_stock"])
        exp_count = len(alerts["expired"])
        exp7_count = len(alerts["expiring_7_days"])
        exp30_count = len(alerts["expiring_30_days"])

        st.markdown(
            f"""
            <div class="sidebar-alert-card">
                <div class="sidebar-alert-row">
                    <span class="sidebar-alert-left">
                        <span class="status-dot {'dot-warning' if low_count else 'dot-emerald'}"></span>
                        Low / Out of Stock
                    </span>
                    <span class="sidebar-alert-count">{low_count}</span>
                </div>
                <div class="sidebar-alert-row">
                    <span class="sidebar-alert-left">
                        <span class="status-dot {'dot-danger' if exp_count else 'dot-emerald'}"></span>
                        Expired
                    </span>
                    <span class="sidebar-alert-count">{exp_count}</span>
                </div>
                <div class="sidebar-alert-row">
                    <span class="sidebar-alert-left">
                        <span class="status-dot {'dot-warning' if exp7_count else 'dot-emerald'}"></span>
                        Expiring &le; 7d
                    </span>
                    <span class="sidebar-alert-count">{exp7_count}</span>
                </div>
                <div class="sidebar-alert-row">
                    <span class="sidebar-alert-left">
                        <span class="status-dot dot-emerald"></span>
                        Expiring &le; 30d
                    </span>
                    <span class="sidebar-alert-count">{exp30_count}</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown('<div class="sidebar-section-label" style="margin-top:1.1rem;">Data Management</div>', unsafe_allow_html=True)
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
