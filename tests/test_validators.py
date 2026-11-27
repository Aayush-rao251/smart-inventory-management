"""Unit tests for input validation helpers."""

from __future__ import annotations

import math
from datetime import date, datetime

import pytest

from src.exceptions import ValidationError
from src.validators import (
    validate_non_empty_text,
    validate_non_negative_int,
    validate_non_negative_price,
    validate_optional_date,
    validate_positive_int,
    validate_product_input,
    validate_sale_datetime,
    validate_sale_input,
)


def test_validate_non_empty_text() -> None:
    assert validate_non_empty_text("  Whole Milk  ", "Name") == "Whole Milk"
    with pytest.raises(ValidationError):
        validate_non_empty_text("   ", "Name")
    with pytest.raises(ValidationError):
        validate_non_empty_text(None, "Name")
    with pytest.raises(ValidationError):
        validate_non_empty_text("x" * 121, "Name", max_length=120)


def test_validate_integers() -> None:
    assert validate_non_negative_int(0, "Quantity") == 0
    assert validate_non_negative_int(15, "Quantity") == 15
    assert validate_positive_int(1, "Quantity") == 1

    for bad in (-1, True, False, 1.5, "abc", None):
        with pytest.raises(ValidationError):
            validate_non_negative_int(bad, "Quantity")

    with pytest.raises(ValidationError):
        validate_positive_int(0, "Quantity")


def test_validate_non_negative_price() -> None:
    assert validate_non_negative_price(0, "Price") == 0.0
    assert validate_non_negative_price("12.345", "Price") == 12.35

    for bad in (-0.01, True, math.nan, math.inf, "bad", None):
        with pytest.raises(ValidationError):
            validate_non_negative_price(bad, "Price")


def test_validate_dates() -> None:
    assert validate_optional_date(None) is None
    assert validate_optional_date("") is None
    assert validate_optional_date(date(2026, 12, 1)) == "2026-12-01"
    assert validate_optional_date("2026-12-01") == "2026-12-01"
    with pytest.raises(ValidationError):
        validate_optional_date("01-12-2026")

    assert validate_sale_datetime(datetime(2026, 11, 20, 9, 30, 0)) == "2026-11-20 09:30:00"
    assert validate_sale_datetime("2026-11-20") == "2026-11-20 12:00:00"
    with pytest.raises(ValidationError):
        validate_sale_datetime("not-a-date")


def test_validate_product_and_sale_payloads() -> None:
    prod = validate_product_input(
        name="  Green Tea  ",
        category="Beverages",
        quantity=10,
        purchase_price=1.5,
        selling_price=3.0,
        supplier="TeaCo",
        expiry_date="2027-01-01",
        minimum_stock=4,
    )
    assert prod.name == "Green Tea"
    assert prod.expiry_date == "2027-01-01"

    sale = validate_sale_input(
        product_id=1,
        quantity_sold=2,
        sold_at="2026-11-27 10:00:00",
        notes="  Cash  ",
    )
    assert sale.product_id == 1
    assert sale.quantity_sold == 2
    assert sale.notes == "Cash"
