"""Input validation helpers for products and sales."""

from __future__ import annotations

import math
from datetime import date, datetime
from typing import Any, Optional

from src.exceptions import ValidationError
from src.models import ProductInput, SaleInput


def validate_non_empty_text(value: Any, field_name: str, max_length: int = 120) -> str:
    """Validate and normalize a required string field."""
    if value is None:
        raise ValidationError(f"{field_name} is required.")
    text = str(value).strip()
    if not text:
        raise ValidationError(f"{field_name} cannot be empty.")
    if len(text) > max_length:
        raise ValidationError(f"{field_name} must be at most {max_length} characters.")
    return text


def validate_non_negative_int(value: Any, field_name: str) -> int:
    """Validate an integer >= 0, rejecting booleans and fractional values."""
    if isinstance(value, bool):
        raise ValidationError(f"{field_name} must be a whole number.")
    try:
        if isinstance(value, float) and not value.is_integer():
            raise ValidationError(f"{field_name} must be a whole number.")
        parsed = int(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"{field_name} must be a whole number.") from exc
    if parsed < 0:
        raise ValidationError(f"{field_name} cannot be negative.")
    return parsed


def validate_positive_int(value: Any, field_name: str) -> int:
    """Validate an integer > 0."""
    parsed = validate_non_negative_int(value, field_name)
    if parsed <= 0:
        raise ValidationError(f"{field_name} must be greater than zero.")
    return parsed


def validate_non_negative_price(value: Any, field_name: str) -> float:
    """Validate a finite monetary amount >= 0, rounded to 2 decimal places."""
    if isinstance(value, bool):
        raise ValidationError(f"{field_name} must be a valid number.")
    try:
        parsed = float(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"{field_name} must be a valid number.") from exc
    if not math.isfinite(parsed):
        raise ValidationError(f"{field_name} must be a finite number.")
    if parsed < 0:
        raise ValidationError(f"{field_name} cannot be negative.")
    return round(parsed, 2)


def validate_optional_date(value: Any, field_name: str = "Expiry date") -> Optional[str]:
    """Validate an optional date value and normalize to YYYY-MM-DD."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    text = str(value).strip()
    if not text:
        return None
    try:
        parsed = date.fromisoformat(text)
    except ValueError as exc:
        raise ValidationError(f"{field_name} must be in YYYY-MM-DD format.") from exc
    return parsed.isoformat()


def validate_sale_datetime(value: Any) -> str:
    """Validate and normalize a sale timestamp to YYYY-MM-DD HH:MM:SS."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(value, date):
        return f"{value.isoformat()} 12:00:00"
    text = str(value).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            parsed = datetime.strptime(text, fmt)
            if fmt == "%Y-%m-%d":
                return f"{parsed.strftime('%Y-%m-%d')} 12:00:00"
            return parsed.strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            continue
    raise ValidationError("Sale date/time must be in YYYY-MM-DD or YYYY-MM-DD HH:MM:SS format.")


def validate_product_input(
    *,
    name: Any,
    category: Any,
    quantity: Any,
    purchase_price: Any,
    selling_price: Any,
    supplier: Any,
    expiry_date: Any,
    minimum_stock: Any,
) -> ProductInput:
    """Validate all fields for creating or updating a product."""
    return ProductInput(
        name=validate_non_empty_text(name, "Product name", max_length=120),
        category=validate_non_empty_text(category, "Category", max_length=60),
        quantity=validate_non_negative_int(quantity, "Quantity"),
        purchase_price=validate_non_negative_price(purchase_price, "Purchase price"),
        selling_price=validate_non_negative_price(selling_price, "Selling price"),
        supplier=validate_non_empty_text(supplier, "Supplier", max_length=120),
        expiry_date=validate_optional_date(expiry_date, "Expiry date"),
        minimum_stock=validate_non_negative_int(minimum_stock, "Minimum stock"),
    )


def validate_sale_input(
    *,
    product_id: Any,
    quantity_sold: Any,
    sold_at: Any = None,
    notes: Any = "",
) -> SaleInput:
    """Validate fields for recording a sale."""
    pid = validate_positive_int(product_id, "Product ID")
    qty = validate_positive_int(quantity_sold, "Quantity sold")
    timestamp = validate_sale_datetime(sold_at)
    clean_notes = "" if notes is None else str(notes).strip()
    if len(clean_notes) > 250:
        raise ValidationError("Sale notes must be at most 250 characters.")
    return SaleInput(
        product_id=pid,
        quantity_sold=qty,
        sold_at=timestamp,
        notes=clean_notes,
    )
