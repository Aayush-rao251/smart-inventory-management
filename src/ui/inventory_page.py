"""Inventory Management page: catalog table, search, filters, CRUD forms, and CSV exports."""

from __future__ import annotations

from datetime import date

import streamlit as st

from src.config import CURRENCY_SYMBOL
from src.exceptions import InventoryAppError
from src.services.inventory_service import (
    add_product,
    delete_product,
    get_categories,
    list_products,
    products_to_dataframe,
    update_product,
)
from src.ui.styles import (
    format_currency,
    render_kpi_card,
    render_page_header,
    render_section_header,
)
from src.validators import validate_product_input

_STOCK_BADGE_MAP = {
    "In Stock": "● In Stock",
    "Low Stock": "▲ Low Stock",
    "Out of Stock": "✕ Out of Stock",
}

_EXPIRY_BADGE_MAP = {
    "Fresh": "● Fresh",
    "No Expiry": "○ No Expiry",
    "Expiring <= 30d": "◔ <= 30 Days",
    "Expiring <= 7d": "▲ <= 7 Days",
    "Expired": "✕ Expired",
}


def render_inventory_page() -> None:
    """Render product catalog management (CRUD, search, filters, CSV export)."""
    all_products = list_products()
    render_page_header(
        "Inventory Catalog",
        "Search, monitor stock & expiry status, manage SKUs, and export catalog data.",
        badge_label=f"{len(all_products)} SKUs",
    )

    if "inventory_flash_success" in st.session_state:
        st.success(st.session_state.pop("inventory_flash_success"))

    tab_catalog, tab_add, tab_edit, tab_delete = st.tabs(
        ["Product Catalog & Search", "Add Product", "Edit Product", "Delete Product"]
    )

    categories = get_categories()

    with tab_catalog:
        with st.container(border=True):
            render_section_header("Filter & Search Catalog")
            f1, f2, f3, f4 = st.columns([2.2, 1.2, 1.2, 1.2])
            search_query = f1.text_input(
                "Search products",
                placeholder="Search by product name, category, or supplier...",
                key="inv_search_input",
            )
            cat_filter = f2.selectbox(
                "Category",
                options=["All"] + categories,
                key="inv_cat_filter",
            )
            stock_filter = f3.selectbox(
                "Stock Status",
                options=["All", "In Stock", "Low Stock Only", "Out of Stock", "Low or Out of Stock"],
                key="inv_stock_filter",
            )
            expiry_filter = f4.selectbox(
                "Expiry Status",
                options=["All", "Expired", "Expiring <= 7d", "Expiring <= 30d", "Fresh", "No Expiry"],
                key="inv_expiry_filter",
            )

        filtered_products = list_products(
            search=search_query,
            category=cat_filter,
            stock_filter=stock_filter,
            expiry_filter=expiry_filter,
        )
        df_filtered = products_to_dataframe(filtered_products)
        df_all = products_to_dataframe(all_products)

        matching_units = int(df_filtered["Quantity"].sum()) if not df_filtered.empty else 0
        cost_val = float(df_filtered["Stock Value (Cost)"].sum()) if not df_filtered.empty else 0.0
        retail_val = float(df_filtered["Stock Value (Retail)"].sum()) if not df_filtered.empty else 0.0
        low_matching = (
            int(df_filtered["Stock Status"].isin(["Low Stock", "Out of Stock"]).sum())
            if not df_filtered.empty
            else 0
        )

        m1, m2, m3, m4 = st.columns(4)
        with m1:
            render_kpi_card("Matching Products", f"{len(filtered_products):,}", f"Out of {len(all_products):,} total SKUs", icon="package", tone="emerald")
        with m2:
            render_kpi_card("Matching Units", f"{matching_units:,}", f"{low_matching} low or out-of-stock SKUs", icon="layers", tone="warning" if low_matching > 0 else "emerald")
        with m3:
            render_kpi_card("Cost Value (Filtered)", format_currency(cost_val), "At unit purchase price", icon="vault", tone="neutral")
        with m4:
            render_kpi_card("Retail Value (Filtered)", format_currency(retail_val), "At unit selling price", icon="trending", tone="emerald")

        # Status badge summary bar
        in_stock_cnt = int((df_filtered["Stock Status"] == "In Stock").sum()) if not df_filtered.empty else 0
        low_cnt = int((df_filtered["Stock Status"] == "Low Stock").sum()) if not df_filtered.empty else 0
        out_cnt = int((df_filtered["Stock Status"] == "Out of Stock").sum()) if not df_filtered.empty else 0
        exp_cnt = int((df_filtered["Expiry Status"] == "Expired").sum()) if not df_filtered.empty else 0
        soon_cnt = int((df_filtered["Expiry Status"] == "Expiring <= 7d").sum()) if not df_filtered.empty else 0

        st.markdown(
            f"""
            <div class="badge-row">
                <span class="saas-badge badge-emerald">In Stock: {in_stock_cnt}</span>
                <span class="saas-badge badge-warning">Low Stock: {low_cnt}</span>
                <span class="saas-badge badge-danger">Out of Stock: {out_cnt}</span>
                <span class="saas-badge badge-danger">Expired: {exp_cnt}</span>
                <span class="saas-badge badge-warning">Expiring &le; 7d: {soon_cnt}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if df_filtered.empty:
            st.info("No products match the selected filters.")
        else:
            display_df = df_filtered.copy()
            display_df["Stock Status"] = display_df["Stock Status"].map(lambda s: _STOCK_BADGE_MAP.get(s, s))
            display_df["Expiry Status"] = display_df["Expiry Status"].map(lambda s: _EXPIRY_BADGE_MAP.get(s, s))
            display_df["Expiry Date"] = display_df["Expiry Date"].replace("", "—")
            st.dataframe(
                display_df,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "ID": st.column_config.NumberColumn(width="small"),
                    "Purchase Price": st.column_config.NumberColumn(format=f"{CURRENCY_SYMBOL}%.2f"),
                    "Selling Price": st.column_config.NumberColumn(format=f"{CURRENCY_SYMBOL}%.2f"),
                    "Unit Margin": st.column_config.NumberColumn(format=f"{CURRENCY_SYMBOL}%.2f"),
                    "Stock Value (Cost)": st.column_config.NumberColumn(format=f"{CURRENCY_SYMBOL}%.2f"),
                    "Stock Value (Retail)": st.column_config.NumberColumn(format=f"{CURRENCY_SYMBOL}%.2f"),
                },
            )

        with st.container(border=True):
            render_section_header("Export Catalog", "Download filtered or complete inventory snapshots as CSV")
            exp1, exp2 = st.columns(2)
            exp1.download_button(
                label="Export Filtered Products (CSV)",
                data=df_filtered.to_csv(index=False).encode("utf-8"),
                file_name=f"products_filtered_{date.today().isoformat()}.csv",
                mime="text/csv",
                disabled=df_filtered.empty,
                use_container_width=True,
            )
            exp2.download_button(
                label="Export All Products (CSV)",
                data=df_all.to_csv(index=False).encode("utf-8"),
                file_name=f"products_all_{date.today().isoformat()}.csv",
                mime="text/csv",
                disabled=df_all.empty,
                use_container_width=True,
            )

    with tab_add:
        render_section_header("Add a New Product", "Create a new retail SKU with pricing, supplier, and alert thresholds")
        with st.form("add_product_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            name = c1.text_input("Product Name *", placeholder="e.g., Organic Honey 500g")
            selected_cat = c2.selectbox("Category *", options=categories + ["+ Custom Category"])
            custom_cat = c2.text_input(
                "Custom Category Name (if '+ Custom Category' selected)",
                placeholder="e.g., Frozen Foods",
            )

            c3, c4, c5 = st.columns(3)
            quantity = c3.number_input("Initial Quantity *", min_value=0, step=1, value=0)
            purchase_price = c4.number_input(
                "Purchase Price *", min_value=0.0, step=0.10, value=0.0, format="%.2f"
            )
            selling_price = c5.number_input(
                "Selling Price *", min_value=0.0, step=0.10, value=0.0, format="%.2f"
            )

            c6, c7, c8 = st.columns(3)
            supplier = c6.text_input("Supplier *", placeholder="e.g., FreshFarms Wholesale")
            minimum_stock = c7.number_input("Minimum Stock Alert Threshold *", min_value=0, step=1, value=5)
            has_expiry = c8.checkbox("Product has expiry date", value=True)
            expiry_val = c8.date_input("Expiry Date", value=date.today())

            submitted = st.form_submit_button("Add Product", type="primary", use_container_width=True)
            if submitted:
                category_final = custom_cat.strip() if selected_cat == "+ Custom Category" else selected_cat
                try:
                    payload = validate_product_input(
                        name=name,
                        category=category_final,
                        quantity=int(quantity),
                        purchase_price=float(purchase_price),
                        selling_price=float(selling_price),
                        supplier=supplier,
                        expiry_date=expiry_val if has_expiry else None,
                        minimum_stock=int(minimum_stock),
                    )
                    created = add_product(payload)
                    warn_note = (
                        " (Note: Selling price is below purchase price.)"
                        if created.selling_price < created.purchase_price
                        else ""
                    )
                    st.session_state["inventory_flash_success"] = (
                        f"Added '{created.name}' (ID #{created.id}) with {created.quantity} units.{warn_note}"
                    )
                    st.rerun()
                except InventoryAppError as exc:
                    st.error(str(exc))

    with tab_edit:
        render_section_header("Edit Existing Product", "Update pricing, inventory counts, supplier details, or expiry dates")
        if not all_products:
            st.info("No products available to edit.")
        else:
            product_map = {p.id: p for p in all_products}
            selected_id = st.selectbox(
                "Select Product to Edit",
                options=[p.id for p in all_products],
                format_func=lambda pid: f"#{pid} — {product_map[pid].name} ({product_map[pid].supplier})",
                key="edit_product_selector",
            )
            current = product_map[selected_id]
            cat_options = categories if current.category in categories else sorted(set(categories) | {current.category})

            with st.form(f"edit_product_form_{selected_id}"):
                e1, e2 = st.columns(2)
                edit_name = e1.text_input("Product Name *", value=current.name)
                edit_cat = e2.selectbox(
                    "Category *",
                    options=cat_options + ["+ Custom Category"],
                    index=cat_options.index(current.category),
                )
                edit_custom_cat = e2.text_input(
                    "Custom Category Name (if '+ Custom Category' selected)",
                    value="",
                )

                e3, e4, e5 = st.columns(3)
                edit_qty = e3.number_input("Quantity *", min_value=0, step=1, value=int(current.quantity))
                edit_purchase = e4.number_input(
                    "Purchase Price *",
                    min_value=0.0,
                    step=0.10,
                    value=float(current.purchase_price),
                    format="%.2f",
                )
                edit_selling = e5.number_input(
                    "Selling Price *",
                    min_value=0.0,
                    step=0.10,
                    value=float(current.selling_price),
                    format="%.2f",
                )

                e6, e7, e8 = st.columns(3)
                edit_supplier = e6.text_input("Supplier *", value=current.supplier)
                edit_min_stock = e7.number_input(
                    "Minimum Stock *", min_value=0, step=1, value=int(current.minimum_stock)
                )
                edit_has_expiry = e8.checkbox(
                    "Has expiry date",
                    value=current.expiry_date is not None,
                    key=f"edit_has_exp_{selected_id}",
                )
                default_exp = date.fromisoformat(current.expiry_date) if current.expiry_date else date.today()
                edit_expiry = e8.date_input(
                    "Expiry Date",
                    value=default_exp,
                    key=f"edit_exp_date_{selected_id}",
                )

                save_btn = st.form_submit_button("Save Changes", type="primary", use_container_width=True)
                if save_btn:
                    cat_final = edit_custom_cat.strip() if edit_cat == "+ Custom Category" else edit_cat
                    try:
                        payload = validate_product_input(
                            name=edit_name,
                            category=cat_final,
                            quantity=int(edit_qty),
                            purchase_price=float(edit_purchase),
                            selling_price=float(edit_selling),
                            supplier=edit_supplier,
                            expiry_date=edit_expiry if edit_has_expiry else None,
                            minimum_stock=int(edit_min_stock),
                        )
                        updated = update_product(selected_id, payload)
                        st.session_state["inventory_flash_success"] = (
                            f"Updated '{updated.name}' (ID #{updated.id})."
                        )
                        st.rerun()
                    except InventoryAppError as exc:
                        st.error(str(exc))

    with tab_delete:
        render_section_header("Delete Product", "Remove discontinued SKUs while keeping historical sales reports intact")
        if not all_products:
            st.info("No products available to delete.")
        else:
            with st.container(border=True):
                product_map = {p.id: p for p in all_products}
                del_id = st.selectbox(
                    "Select Product to Delete",
                    options=[p.id for p in all_products],
                    format_func=lambda pid: (
                        f"#{pid} — {product_map[pid].name} | Stock: {product_map[pid].quantity} | "
                        f"Supplier: {product_map[pid].supplier}"
                    ),
                    key="delete_product_selector",
                )
                target = product_map[del_id]
                st.warning(
                    f"You are about to permanently delete **{target.name}** (Category: {target.category}, "
                    f"Current Stock: {target.quantity}). Past sales records for this item will remain "
                    "preserved in financial reports."
                )
                confirm_del = st.checkbox(
                    f"Confirm permanent deletion of '{target.name}'",
                    key=f"confirm_delete_{del_id}",
                )
                if st.button("Delete Selected Product", type="primary", disabled=not confirm_del):
                    try:
                        delete_product(del_id)
                        st.session_state["inventory_flash_success"] = f"Deleted product '{target.name}'."
                        st.rerun()
                    except InventoryAppError as exc:
                        st.error(str(exc))
