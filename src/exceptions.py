"""Custom domain exceptions for Smart Inventory Management."""

from __future__ import annotations


class InventoryAppError(Exception):
    """Base exception for application-level errors."""


class ValidationError(InventoryAppError, ValueError):
    """Raised when user or caller input fails validation."""


class ProductNotFoundError(InventoryAppError, LookupError):
    """Raised when a requested product does not exist."""


class DuplicateProductError(InventoryAppError, ValueError):
    """Raised when attempting to create a duplicate product for the same supplier."""


class InsufficientStockError(InventoryAppError, ValueError):
    """Raised when a sale exceeds available inventory."""
