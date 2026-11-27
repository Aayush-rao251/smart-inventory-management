"""Inventory Management page: search, filter, add, edit, delete, and CSV export."""

from __future__ import annotations

from datetime import date

import streamlit as st

from src.exceptions import InventoryAppError
from src.services.inventory_service import (
    add_product,
    delete_product,
    get_categories,
    list_products,
    products_to_dataframe,
    update_product,
)
from src.ui.styles import format_currency
from src.validators import validate_product_input


def render_inventory_page() -> None:
    """Render product catalog management (CRUD, search, filters, CSV export)."""
    st.title("Inventory Management")
    st.caption("Search, add, update, delete, and export your retail product catalog.")

    if "inventory_flash_success" in st.session_state:
        st.success(st.session_state.pop("inventory_flash_success"))

    tab_catalog, tab_add, tab_edit, tab_delete = st.tabs(
        ["Product Catalog & Search", "Add Product", "Edit Product", "Delete Product"]
    )

    categories = get_categories()
    all_products = list_products()

    with tab_catalog:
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

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Matching Products", len(filtered_products))
        m2.metric(
            "Matching Units",
            int(df_filtered["Quantity"].sum()) if not df_filtered.empty else 0,
        )
        m3.metric(
            "Cost Value (Filtered)",
            format_currency(float(df_filtered["Stock Value (Cost)"].sum()))
            if not df_filtered.empty
            else format_currency(0.0),
        )
        m4.metric(
            "Retail Value (Filtered)",
            format_currency(float(df_filtered["Stock Value (Retail)"].sum()))
            if not df_filtered.empty
            else format_currency(0.0),
        )

        if df_filtered.empty:
            st.info("No products match the selected filters.")
        else:
            st.dataframe(df_filtered, use_container_width=True, hide_index=True)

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
        st.subheader("Add a New Product")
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
        st.subheader("Edit Existing Product")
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
        st.subheader("Delete Product")
        if not all_products:
            st.info("No products available to delete.")
        else:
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
                f"You are about to delete **{target.name}** (Category: {target.category}, "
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
