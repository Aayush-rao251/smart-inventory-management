"""Domain models for products, sales, alerts, and reorder suggestions."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Optional


@dataclass(frozen=True)
class ProductInput:
    """Validated payload for creating or updating a product."""

    name: str
    category: str
    quantity: int
    purchase_price: float
    selling_price: float
    supplier: str
    expiry_date: Optional[str]
    minimum_stock: int


@dataclass(frozen=True)
class Product:
    """Persisted product entity."""

    id: int
    name: str
    category: str
    quantity: int
    purchase_price: float
    selling_price: float
    supplier: str
    expiry_date: Optional[str]
    minimum_stock: int
    created_at: str
    updated_at: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class SaleInput:
    """Validated payload for recording a sale."""

    product_id: int
    quantity_sold: int
    sold_at: Optional[str] = None
    notes: str = ""


@dataclass(frozen=True)
class Sale:
    """Persisted sale transaction entity."""

    id: int
    product_id: Optional[int]
    product_name: str
    category: str
    quantity_sold: int
    unit_purchase_price: float
    unit_selling_price: float
    total_revenue: float
    total_cost: float
    gross_profit: float
    sold_at: str
    notes: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
