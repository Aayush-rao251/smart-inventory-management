"""UI smoke and workflow tests using Streamlit AppTest against an isolated temporary DB."""

from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import src.config
import src.database


APP_PATH = Path(__file__).resolve().parent.parent / "app.py"


def _run_app_with_temp_db(monkeypatch: pytest.MonkeyPatch, db_path: Path) -> AppTest:
    monkeypatch.setenv("SMART_INVENTORY_DB_PATH", str(db_path))
    monkeypatch.setattr(src.config, "DEFAULT_DB_PATH", db_path)
    monkeypatch.setattr(src.database, "DEFAULT_DB_PATH", db_path)
    at = AppTest.from_file(str(APP_PATH), default_timeout=20)
    at.run()
    return at


def test_navigation_across_all_pages_without_errors(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "ui_nav.db"
    at = _run_app_with_temp_db(monkeypatch, db_path)
    assert not at.exception

    for page_name in [
        "Dashboard",
        "Inventory Management",
        "Sales & Reports",
        "Alerts & Reorder",
    ]:
        at.radio(key="nav_page").set_value(page_name).run()
        assert not at.exception, f"Unexpected exception on page {page_name}: {at.exception}"


def test_add_product_and_record_sale_and_reject_insufficient_stock(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "ui_workflow.db"
    at = _run_app_with_temp_db(monkeypatch, db_path)
    assert not at.exception

    # Clear sample data via sidebar controls first so product state is deterministic
    at.checkbox(key="sidebar_confirm_clear").check().run()
    clear_btn = [b for b in at.button if b.label == "Clear All Data"][0]
    clear_btn.click().run()
    assert not at.exception

    # Navigate to Inventory Management and add a product
    at.radio(key="nav_page").set_value("Inventory Management").run()
    assert not at.exception

    # Fill Add Product form
    text_inputs = [t for t in at.text_input if t.key != "inv_search_input"]
    # Order inside add_product_form: Product Name *, Custom Category Name, Supplier *
    name_input = [t for t in text_inputs if t.label == "Product Name *"][0]
    supplier_input = [t for t in text_inputs if t.label == "Supplier *"][0]
    name_input.set_value("Test Espresso Beans")
    supplier_input.set_value("BeanWorks")

    qty_input = [n for n in at.number_input if n.label == "Initial Quantity *"][0]
    purchase_input = [n for n in at.number_input if n.label == "Purchase Price *"][0]
    selling_input = [n for n in at.number_input if n.label == "Selling Price *"][0]
    min_input = [n for n in at.number_input if n.label == "Minimum Stock Alert Threshold *"][0]

    qty_input.set_value(5)
    purchase_input.set_value(4.00)
    selling_input.set_value(8.50)
    min_input.set_value(2)

    add_submit = [b for b in at.button if b.label == "Add Product"][0]
    add_submit.click().run()
    assert not at.exception
    assert any("Test Espresso Beans" in s.value for s in at.success)

    # Navigate to Sales & Reports and test insufficient stock rejection first
    at.radio(key="nav_page").set_value("Sales & Reports").run()
    assert not at.exception

    at.number_input(key="single_sale_qty").set_value(99).run()
    record_btn = [b for b in at.button if b.label == "Record Sale"][0]
    record_btn.click().run()
    assert not at.exception
    assert any("Insufficient stock" in e.value for e in at.error)

    # Record a valid sale of 2 units
    at.number_input(key="single_sale_qty").set_value(2).run()
    record_btn = [b for b in at.button if b.label == "Record Sale"][0]
    record_btn.click().run()
    assert not at.exception
    assert any("Test Espresso Beans" in s.value for s in at.success)
