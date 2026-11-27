"""Custom CSS and formatting helpers for the Streamlit UI."""

from __future__ import annotations

import streamlit as st

from src.config import CURRENCY_SYMBOL


def format_currency(amount: float) -> str:
    """Format a monetary amount with configured currency symbol."""
    sign = "-" if amount < 0 else ""
    return f"{sign}{CURRENCY_SYMBOL}{abs(amount):,.2f}"


def inject_custom_styles() -> None:
    """Apply clean, theme-safe styling to metrics, badges, and layout."""
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 2.5rem;
        }
        [data-testid="stMetric"] {
            background-color: rgba(128, 128, 128, 0.06);
            border: 1px solid rgba(128, 128, 128, 0.18);
            border-radius: 10px;
            padding: 0.85rem 1rem;
        }
        .alert-banner {
            padding: 0.75rem 1rem;
            border-radius: 8px;
            border-left: 4px solid;
            margin-bottom: 0.75rem;
            background-color: rgba(128, 128, 128, 0.06);
        }
        .alert-critical { border-left-color: #ef4444; }
        .alert-warning { border-left-color: #f59e0b; }
        .alert-info { border-left-color: #3b82f6; }
        </style>
        """,
        unsafe_allow_html=True,
    )
