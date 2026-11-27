"""Sales & Reports page: POS checkout, ledger history, revenue/profit analytics, and CSV exports."""

from __future__ import annotations

import html
from datetime import date, datetime, timedelta

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.config import CURRENCY_SYMBOL
from src.exceptions import InventoryAppError
from src.services.analytics_service import (
    get_category_sales_summary,
    get_top_products_summary,
)
from src.services.inventory_service import classify_expiry, get_categories, list_products
from src.services.sales_service import (
    get_date_wise_sales_report,
    list_sales,
    record_cart_sales,
    record_sale,
    sales_to_dataframe,
)
from src.ui.styles import (
    ACCENT_EMERALD,
    ACCENT_MINT,
    COLOR_SLATE,
    apply_dark_plotly_theme,
    format_currency,
    render_kpi_card,
    render_page_header,
    render_section_header,
)
from src.validators import validate_sale_input


def _render_record_sale_tab() -> None:
    products = list_products()
    if not products:
        st.info("Add products in **Inventory** before recording sales.")
        return

    sale_mode = st.radio(
        "Checkout Mode",
        options=["Single Item Sale", "Multi-Item Cart"],
        horizontal=True,
        key="sales_checkout_mode",
    )
    product_map = {p.id: p for p in products}

    if sale_mode == "Single Item Sale":
        left_col, right_col = st.columns([1.25, 1.0])
        with left_col:
            with st.container(border=True):
                render_section_header("Transaction Entry", "Select product and quantity with automatic stock validation")
                selected_id = st.selectbox(
                    "Select Product",
                    options=[p.id for p in products],
                    format_func=lambda pid: (
                        f"{product_map[pid].name} ({product_map[pid].category}) — "
                        f"Stock: {product_map[pid].quantity} | {format_currency(product_map[pid].selling_price)}"
                    ),
                    key="single_sale_product_id",
                )
                selected_prod = product_map[selected_id]

                exp_status, days_left = classify_expiry(selected_prod.expiry_date)
                if selected_prod.quantity == 0:
                    st.error(f"'{selected_prod.name}' is currently out of stock (0 units available).")
                elif exp_status == "Expired":
                    st.warning(
                        f"Expiry Alert: '{selected_prod.name}' expired {abs(days_left)} day(s) ago "
                        f"({selected_prod.expiry_date})."
                    )
                elif exp_status == "Expiring <= 7d":
                    st.warning(
                        f"Expiry Alert: '{selected_prod.name}' expires in {days_left} day(s) "
                        f"({selected_prod.expiry_date})."
                    )

                qty_sold = st.number_input(
                    "Quantity to Sell",
                    min_value=1,
                    step=1,
                    value=1,
                    key="single_sale_qty",
                )
                d_col, t_col = st.columns(2)
                s_date = d_col.date_input("Sale Date", value=date.today(), key="single_sale_date")
                s_time = t_col.time_input(
                    "Sale Time",
                    value=datetime.now().time().replace(microsecond=0),
                    key="single_sale_time",
                )
                notes = st.text_input("Notes (optional)", placeholder="e.g., Counter sale, Cash", key="single_sale_notes")

        with right_col:
            with st.container(border=True):
                render_section_header("Sale Financial Summary", "Live revenue, cost, gross profit, and stock impact")
                qty_int = int(qty_sold)
                est_revenue = round(selected_prod.selling_price * qty_int, 2)
                est_cost = round(selected_prod.purchase_price * qty_int, 2)
                est_profit = round(est_revenue - est_cost, 2)
                est_margin = round((est_profit / est_revenue) * 100, 1) if est_revenue > 0 else 0.0
                remaining = selected_prod.quantity - qty_int

                if remaining < 0:
                    stock_text = f"Insufficient ({remaining})"
                    stock_color = "#EF4444"
                elif remaining <= selected_prod.minimum_stock:
                    stock_text = f"{remaining} units (Low Stock)"
                    stock_color = "#F59E0B"
                else:
                    stock_text = f"{remaining} units"
                    stock_color = "#34D399"

                st.markdown(
                    f"""
                    <div class="summary-panel">
                        <div class="summary-row">
                            <span class="summary-key">Product</span>
                            <span class="summary-val">{html.escape(selected_prod.name)}</span>
                        </div>
                        <div class="summary-row">
                            <span class="summary-key">Available Stock</span>
                            <span class="summary-val">{selected_prod.quantity} units</span>
                        </div>
                        <div class="summary-row">
                            <span class="summary-key">Unit Selling Price</span>
                            <span class="summary-val">{format_currency(selected_prod.selling_price)}</span>
                        </div>
                        <div class="summary-row">
                            <span class="summary-key">Unit Purchase Cost</span>
                            <span class="summary-val">{format_currency(selected_prod.purchase_price)}</span>
                        </div>
                        <div class="summary-row">
                            <span class="summary-key">Total Revenue</span>
                            <span class="summary-val">{format_currency(est_revenue)}</span>
                        </div>
                        <div class="summary-row">
                            <span class="summary-key">Total Cost</span>
                            <span class="summary-val">{format_currency(est_cost)}</span>
                        </div>
                        <div class="summary-row">
                            <span class="summary-key">Gross Profit</span>
                            <span class="summary-val" style="color:#34D399;">{format_currency(est_profit)} ({est_margin:.1f}%)</span>
                        </div>
                        <div class="summary-row">
                            <span class="summary-key">Projected Stock After Sale</span>
                            <span class="summary-val" style="color:{stock_color};">{html.escape(stock_text)}</span>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                if st.button("Record Sale", type="primary", use_container_width=True):
                    sold_dt = datetime.combine(s_date, s_time)
                    try:
                        sale_input = validate_sale_input(
                            product_id=selected_id,
                            quantity_sold=qty_int,
                            sold_at=sold_dt,
                            notes=notes,
                        )
                        sale = record_sale(sale_input)
                        st.session_state["sales_flash_success"] = (
                            f"Sale #{sale.id} recorded: {sale.quantity_sold} × {sale.product_name} | "
                            f"Revenue: {format_currency(sale.total_revenue)} | "
                            f"Gross Profit: {format_currency(sale.gross_profit)}."
                        )
                        st.rerun()
                    except InventoryAppError as exc:
                        st.error(str(exc))

    else:
        st.session_state.setdefault("sale_cart", [])
        cart: list[dict] = st.session_state["sale_cart"]

        c_left, c_right = st.columns([1.05, 1.25])
        with c_left:
            with st.container(border=True):
                render_section_header("Add Item to Cart", "Build an atomic multi-item checkout basket")
                cart_pid = st.selectbox(
                    "Product",
                    options=[p.id for p in products],
                    format_func=lambda pid: (
                        f"{product_map[pid].name} — Stock: {product_map[pid].quantity} | "
                        f"{format_currency(product_map[pid].selling_price)}"
                    ),
                    key="cart_product_selector",
                )
                cart_qty = st.number_input("Quantity", min_value=1, step=1, value=1, key="cart_qty_input")
                if st.button("Add to Cart", use_container_width=True):
                    prod = product_map[cart_pid]
                    existing_in_cart = sum(
                        item["quantity"] for item in cart if item["product_id"] == cart_pid
                    )
                    if existing_in_cart + int(cart_qty) > prod.quantity:
                        st.error(
                            f"Cannot add {int(cart_qty)} units of '{prod.name}'. "
                            f"Available: {prod.quantity}, already in cart: {existing_in_cart}."
                        )
                    else:
                        merged = False
                        for item in cart:
                            if item["product_id"] == cart_pid:
                                item["quantity"] += int(cart_qty)
                                merged = True
                                break
                        if not merged:
                            cart.append({"product_id": cart_pid, "quantity": int(cart_qty)})
                        st.rerun()

        with c_right:
            with st.container(border=True):
                render_section_header("Current Checkout Basket")
                if not cart:
                    st.info("Cart is empty. Add one or more products from the left.")
                else:
                    cart_rows = []
                    total_rev = 0.0
                    total_cost = 0.0
                    for idx, item in enumerate(cart):
                        prod = product_map.get(item["product_id"])
                        if prod is None:
                            continue
                        rev = round(prod.selling_price * item["quantity"], 2)
                        cost = round(prod.purchase_price * item["quantity"], 2)
                        total_rev = round(total_rev + rev, 2)
                        total_cost = round(total_cost + cost, 2)
                        cart_rows.append(
                            {
                                "#": idx + 1,
                                "Product": prod.name,
                                "Qty": item["quantity"],
                                "Available": prod.quantity,
                                "Unit Price": prod.selling_price,
                                "Line Revenue": rev,
                                "Line Profit": round(rev - cost, 2),
                            }
                        )
                    st.dataframe(
                        pd.DataFrame(cart_rows),
                        use_container_width=True,
                        hide_index=True,
                        column_config={
                            "Unit Price": st.column_config.NumberColumn(format=f"{CURRENCY_SYMBOL}%.2f"),
                            "Line Revenue": st.column_config.NumberColumn(format=f"{CURRENCY_SYMBOL}%.2f"),
                            "Line Profit": st.column_config.NumberColumn(format=f"{CURRENCY_SYMBOL}%.2f"),
                        },
                    )
                    total_profit = round(total_rev - total_cost, 2)
                    st.markdown(
                        f"""
                        <div class="badge-row">
                            <span class="saas-badge badge-neutral">Revenue: {format_currency(total_rev)}</span>
                            <span class="saas-badge badge-neutral">Cost: {format_currency(total_cost)}</span>
                            <span class="saas-badge badge-emerald">Gross Profit: {format_currency(total_profit)}</span>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                    cart_date = st.date_input("Checkout Date", value=date.today(), key="cart_sale_date")
                    cart_notes = st.text_input("Order Notes (optional)", key="cart_sale_notes")

                    b1, b2 = st.columns(2)
                    if b1.button("Complete Cart Checkout", type="primary", use_container_width=True):
                        sold_dt = datetime.combine(
                            cart_date, datetime.now().time().replace(microsecond=0)
                        )
                        try:
                            sale_inputs = [
                                validate_sale_input(
                                    product_id=item["product_id"],
                                    quantity_sold=item["quantity"],
                                    sold_at=sold_dt,
                                    notes=cart_notes,
                                )
                                for item in cart
                            ]
                            sales = record_cart_sales(sale_inputs)
                            st.session_state["sale_cart"] = []
                            st.session_state["sales_flash_success"] = (
                                f"Recorded {len(sales)} cart items | Total Revenue: {format_currency(total_rev)} | "
                                f"Gross Profit: {format_currency(total_profit)}."
                            )
                            st.rerun()
                        except InventoryAppError as exc:
                            st.error(str(exc))

                    if b2.button("Clear Cart", use_container_width=True):
                        st.session_state["sale_cart"] = []
                        st.rerun()


def render_sales_page() -> None:
    """Render sales recording, sales ledger, date-wise reports, and analytics charts."""
    render_page_header(
        "Sales & Revenue Analytics",
        "Record point-of-sale transactions, inspect profit margins, and export financial reports.",
    )

    if "sales_flash_success" in st.session_state:
        st.success(st.session_state.pop("sales_flash_success"))

    tab_record, tab_history, tab_reports = st.tabs(
        ["Record Sale", "Sales History & Export", "Date-Wise Reports & Charts"]
    )

    with tab_record:
        _render_record_sale_tab()

    categories = get_categories()
    default_start = date.today() - timedelta(days=30)
    default_end = date.today()

    with tab_history:
        with st.container(border=True):
            render_section_header("Filter Sales Ledger")
            h1, h2, h3, h4 = st.columns([1, 1, 1.1, 1.5])
            hist_start = h1.date_input("From Date", value=default_start, key="hist_start")
            hist_end = h2.date_input("To Date", value=default_end, key="hist_end")
            hist_cat = h3.selectbox("Category", options=["All"] + categories, key="hist_cat")
            hist_search = h4.text_input("Search Sales", placeholder="Product or notes...", key="hist_search")

        if hist_start > hist_end:
            st.error("'From Date' cannot be later than 'To Date'.")
        else:
            filtered_sales = list_sales(
                start_date=hist_start,
                end_date=hist_end,
                category=hist_cat,
                search=hist_search,
            )
            all_sales = list_sales()
            df_filtered = sales_to_dataframe(filtered_sales)
            df_all = sales_to_dataframe(all_sales)

            total_rev = round(float(df_filtered["Total Revenue"].sum()), 2) if not df_filtered.empty else 0.0
            total_cost = round(float(df_filtered["Total Cost"].sum()), 2) if not df_filtered.empty else 0.0
            total_profit = round(total_rev - total_cost, 2)
            margin_pct = round((total_profit / total_rev) * 100, 2) if total_rev > 0 else 0.0
            total_units = int(df_filtered["Quantity Sold"].sum()) if not df_filtered.empty else 0

            k1, k2, k3, k4 = st.columns(4)
            with k1:
                render_kpi_card("Transactions", f"{len(filtered_sales):,}", f"{total_units:,} total units sold", icon="receipt", tone="emerald")
            with k2:
                render_kpi_card("Filtered Revenue", format_currency(total_rev), "Gross sales total", icon="trending", tone="emerald")
            with k3:
                render_kpi_card("Filtered Cost", format_currency(total_cost), "Cost of goods sold", icon="vault", tone="neutral")
            with k4:
                render_kpi_card("Gross Profit", format_currency(total_profit), f"{margin_pct:.1f}% realized margin", icon="check", tone="emerald" if total_profit >= 0 else "danger")

            st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)

            if df_filtered.empty:
                st.info("No sales transactions found for the selected filter criteria.")
            else:
                st.dataframe(
                    df_filtered,
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "Sale ID": st.column_config.NumberColumn(width="small"),
                        "Unit Purchase Price": st.column_config.NumberColumn(format=f"{CURRENCY_SYMBOL}%.2f"),
                        "Unit Selling Price": st.column_config.NumberColumn(format=f"{CURRENCY_SYMBOL}%.2f"),
                        "Total Revenue": st.column_config.NumberColumn(format=f"{CURRENCY_SYMBOL}%.2f"),
                        "Total Cost": st.column_config.NumberColumn(format=f"{CURRENCY_SYMBOL}%.2f"),
                        "Gross Profit": st.column_config.NumberColumn(format=f"{CURRENCY_SYMBOL}%.2f"),
                        "Profit Margin (%)": st.column_config.NumberColumn(format="%.1f%%"),
                    },
                )

            with st.container(border=True):
                render_section_header("Export Sales Data", "Download filtered transactions or the complete sales ledger")
                d1, d2 = st.columns(2)
                d1.download_button(
                    label="Export Filtered Sales (CSV)",
                    data=df_filtered.to_csv(index=False).encode("utf-8"),
                    file_name=f"sales_filtered_{hist_start}_{hist_end}.csv",
                    mime="text/csv",
                    disabled=df_filtered.empty,
                    use_container_width=True,
                )
                d2.download_button(
                    label="Export All Sales (CSV)",
                    data=df_all.to_csv(index=False).encode("utf-8"),
                    file_name=f"sales_all_{date.today().isoformat()}.csv",
                    mime="text/csv",
                    disabled=df_all.empty,
                    use_container_width=True,
                )

    with tab_reports:
        with st.container(border=True):
            render_section_header("Date-Wise Sales & Profit Report", "Aggregate daily revenue, cost, and gross margin")
            r1, r2, r3 = st.columns(3)
            rep_start = r1.date_input("Report From", value=default_start, key="rep_start")
            rep_end = r2.date_input("Report To", value=default_end, key="rep_end")
            rep_cat = r3.selectbox("Category Filter", options=["All"] + categories, key="rep_cat")

        if rep_start > rep_end:
            st.error("'Report From' cannot be later than 'Report To'.")
        else:
            date_report_df = get_date_wise_sales_report(
                start_date=rep_start,
                end_date=rep_end,
                category=rep_cat,
            )
            if date_report_df.empty:
                st.info("No sales data available for the selected date range.")
            else:
                st.dataframe(
                    date_report_df,
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "Revenue": st.column_config.NumberColumn(format=f"{CURRENCY_SYMBOL}%.2f"),
                        "Cost": st.column_config.NumberColumn(format=f"{CURRENCY_SYMBOL}%.2f"),
                        "Gross Profit": st.column_config.NumberColumn(format=f"{CURRENCY_SYMBOL}%.2f"),
                        "Profit Margin (%)": st.column_config.NumberColumn(format="%.1f%%"),
                    },
                )
                st.download_button(
                    label="Export Date-Wise Report (CSV)",
                    data=date_report_df.to_csv(index=False).encode("utf-8"),
                    file_name=f"date_wise_sales_{rep_start}_{rep_end}.csv",
                    mime="text/csv",
                )

                with st.container(border=True):
                    render_section_header("Daily Revenue, Cost & Gross Profit")
                    sorted_df = date_report_df.sort_values("Date")
                    fig_daily = go.Figure()
                    fig_daily.add_trace(
                        go.Bar(x=sorted_df["Date"], y=sorted_df["Revenue"], name="Revenue", marker_color=ACCENT_EMERALD)
                    )
                    fig_daily.add_trace(
                        go.Bar(x=sorted_df["Date"], y=sorted_df["Cost"], name="Cost", marker_color=COLOR_SLATE)
                    )
                    fig_daily.add_trace(
                        go.Scatter(
                            x=sorted_df["Date"],
                            y=sorted_df["Gross Profit"],
                            name="Gross Profit",
                            mode="lines+markers",
                            line=dict(color=ACCENT_MINT, width=2.5),
                        )
                    )
                    fig_daily.update_layout(barmode="group")
                    apply_dark_plotly_theme(
                        fig_daily,
                        height=360,
                        xaxis_title="Date",
                        yaxis_title=f"Amount ({CURRENCY_SYMBOL})",
                    )
                    st.plotly_chart(fig_daily, use_container_width=True)

            c_left, c_right = st.columns(2)
            with c_left:
                with st.container(border=True):
                    render_section_header("Category Revenue, Cost & Profit")
                    cat_df = get_category_sales_summary(start_date=rep_start, end_date=rep_end)
                    if cat_df.empty:
                        st.info("No category sales in range.")
                    else:
                        fig_cat = px.bar(
                            cat_df,
                            x="Category",
                            y=["Revenue", "Cost", "Gross Profit"],
                            barmode="group",
                            color_discrete_map={
                                "Revenue": ACCENT_EMERALD,
                                "Cost": COLOR_SLATE,
                                "Gross Profit": ACCENT_MINT,
                            },
                        )
                        apply_dark_plotly_theme(
                            fig_cat,
                            height=340,
                            yaxis_title=f"Amount ({CURRENCY_SYMBOL})",
                        )
                        st.plotly_chart(fig_cat, use_container_width=True)

            with c_right:
                with st.container(border=True):
                    render_section_header("Top Products by Units Sold")
                    top_df = get_top_products_summary(start_date=rep_start, end_date=rep_end, limit=10)
                    if top_df.empty:
                        st.info("No product sales in range.")
                    else:
                        fig_prod = px.bar(
                            top_df.sort_values("Units Sold", ascending=True),
                            x="Units Sold",
                            y="Product Name",
                            color="Revenue",
                            orientation="h",
                            color_continuous_scale=[[0.0, "#1E3A2F"], [0.5, "#10B981"], [1.0, "#6EE7B7"]],
                        )
                        apply_dark_plotly_theme(
                            fig_prod,
                            height=340,
                            xaxis_title="Units Sold",
                            show_legend=False,
                        )
                        st.plotly_chart(fig_prod, use_container_width=True)
