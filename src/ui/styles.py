"""Design system tokens, dark emerald CSS, reusable SaaS UI components, and Plotly theming."""

from __future__ import annotations

import html
from datetime import date
from typing import Optional

import plotly.graph_objects as go
import streamlit as st

from src.config import CURRENCY_SYMBOL

# Core Dark Emerald Design System Palette
BG_MAIN = "#0B0F0E"
BG_SIDEBAR = "#111916"
BG_CARD = "#151D19"
BG_CARD_ELEVATED = "#19241F"
BORDER_SUBTLE = "#223029"
ACCENT_EMERALD = "#10B981"
ACCENT_MINT = "#34D399"
TEXT_PRIMARY = "#F3F6F4"
TEXT_SECONDARY = "#94A39D"
COLOR_DANGER = "#EF4444"
COLOR_WARNING = "#F59E0B"
COLOR_SLATE = "#64748B"

PLOTLY_PALETTE = [
    "#10B981",
    "#34D399",
    "#059669",
    "#6EE7B7",
    "#64748B",
    "#F59E0B",
    "#94A3B8",
]

_ICONS_SVG: dict[str, str] = {
    "package": (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M16.5 9.4 7.55 4.24"/><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/>'
        '<polyline points="3.29 7 12 12 20.71 7"/><line x1="12" y1="22" x2="12" y2="12"/></svg>'
    ),
    "vault": (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<rect x="2" y="6" width="20" height="12" rx="2"/><circle cx="12" cy="12" r="2"/>'
        '<path d="M6 12h.01M18 12h.01"/></svg>'
    ),
    "trending": (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/>'
        '<polyline points="16 7 22 7 22 13"/></svg>'
    ),
    "alert": (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/>'
        '<line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>'
    ),
    "clock": (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>'
    ),
    "receipt": (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M4 2v20l2-1 2 1 2-1 2 1 2-1 2 1 2-1 2 1V2l-2 1-2-1-2 1-2-1-2 1-2-1-2 1Z"/>'
        '<path d="M16 8h-6a2 2 0 1 0 0 4h4a2 2 0 1 1 0 4H8"/><path d="M12 17.5v-11"/></svg>'
    ),
    "layers": (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<polygon points="12 2 2 7 12 12 22 7 12 2"/>'
        '<polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg>'
    ),
    "check": (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/>'
        '<polyline points="22 4 12 14.01 9 11.01"/></svg>'
    ),
}


def format_currency(amount: float) -> str:
    """Format a monetary amount with configured currency symbol."""
    sign = "-" if amount < 0 else ""
    return f"{sign}{CURRENCY_SYMBOL}{abs(amount):,.2f}"


def inject_custom_styles() -> None:
    """Inject the Dark Emerald SaaS CSS design system into Streamlit."""
    st.markdown(
        f"""
        <style>
        :root {{
            --bg-main: {BG_MAIN};
            --bg-sidebar: {BG_SIDEBAR};
            --bg-card: {BG_CARD};
            --bg-card-elevated: {BG_CARD_ELEVATED};
            --border-subtle: {BORDER_SUBTLE};
            --accent-emerald: {ACCENT_EMERALD};
            --accent-mint: {ACCENT_MINT};
            --text-primary: {TEXT_PRIMARY};
            --text-secondary: {TEXT_SECONDARY};
            --color-danger: {COLOR_DANGER};
            --color-warning: {COLOR_WARNING};
        }}

        html, body, [data-testid="stAppViewContainer"], .stApp {{
            background-color: {BG_MAIN};
            color: {TEXT_PRIMARY};
            font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        }}

        [data-testid="stHeader"] {{
            background: rgba(11, 15, 14, 0.85);
            backdrop-filter: blur(8px);
            border-bottom: 1px solid rgba(34, 48, 41, 0.55);
        }}

        [data-testid="stAppDeployButton"],
        #MainMenu,
        footer {{
            display: none !important;
        }}

        .block-container {{
            padding-top: 1.75rem;
            padding-bottom: 2.75rem;
            padding-left: 2rem;
            padding-right: 2rem;
            max-width: 1440px;
        }}

        /* Sidebar Styling */
        [data-testid="stSidebar"] {{
            background-color: {BG_SIDEBAR};
            border-right: 1px solid {BORDER_SUBTLE};
        }}

        [data-testid="stSidebar"] .block-container,
        [data-testid="stSidebarContent"] {{
            padding-top: 1.25rem;
        }}

        .sidebar-brand {{
            display: flex;
            align-items: center;
            gap: 0.75rem;
            padding: 0.25rem 0.25rem 1rem 0.25rem;
            border-bottom: 1px solid {BORDER_SUBTLE};
            margin-bottom: 1rem;
        }}
        .sidebar-logo {{
            width: 36px;
            height: 36px;
            border-radius: 9px;
            background: rgba(16, 185, 129, 0.14);
            border: 1px solid rgba(16, 185, 129, 0.35);
            color: {ACCENT_MINT};
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
        }}
        .sidebar-brand-title {{
            font-size: 0.98rem;
            font-weight: 700;
            letter-spacing: 0.06em;
            color: {TEXT_PRIMARY};
            line-height: 1.2;
        }}
        .sidebar-brand-sub {{
            font-size: 0.74rem;
            color: {TEXT_SECONDARY};
            margin-top: 2px;
        }}

        /* Sidebar Navigation Pills */
        [data-testid="stSidebar"] div[role="radiogroup"] {{
            gap: 0.3rem;
        }}
        [data-testid="stSidebar"] div[role="radiogroup"] > label {{
            width: 100%;
            margin: 0;
            padding: 0.56rem 0.85rem;
            border-radius: 8px;
            border: 1px solid transparent;
            background-color: transparent;
            transition: background-color 0.15s ease, border-color 0.15s ease;
            cursor: pointer;
        }}
        [data-testid="stSidebar"] div[role="radiogroup"] > label:hover {{
            background-color: rgba(16, 185, 129, 0.08);
            border-color: rgba(34, 48, 41, 0.9);
        }}
        [data-testid="stSidebar"] div[role="radiogroup"] > label > div:first-child {{
            display: none !important;
        }}
        [data-testid="stSidebar"] div[role="radiogroup"] > label p {{
            font-size: 0.90rem;
            font-weight: 500;
            color: {TEXT_SECONDARY};
            margin: 0;
        }}
        [data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) {{
            background-color: rgba(16, 185, 129, 0.14);
            border-color: rgba(16, 185, 129, 0.40);
            box-shadow: inset 3px 0 0 {ACCENT_EMERALD};
        }}
        [data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) p {{
            color: {ACCENT_MINT};
            font-weight: 600;
        }}

        .sidebar-section-label {{
            font-size: 0.70rem;
            font-weight: 600;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: {TEXT_SECONDARY};
            margin: 0.5rem 0 0.5rem 0.15rem;
        }}
        .sidebar-alert-card {{
            background-color: {BG_CARD};
            border: 1px solid {BORDER_SUBTLE};
            border-radius: 10px;
            padding: 0.75rem 0.85rem;
            margin-bottom: 0.5rem;
        }}
        .sidebar-alert-row {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0.28rem 0;
            font-size: 0.82rem;
            color: {TEXT_SECONDARY};
        }}
        .sidebar-alert-left {{
            display: flex;
            align-items: center;
            gap: 0.45rem;
        }}
        .status-dot {{
            width: 7px;
            height: 7px;
            border-radius: 50%;
            display: inline-block;
        }}
        .dot-emerald {{ background-color: {ACCENT_EMERALD}; }}
        .dot-warning {{ background-color: {COLOR_WARNING}; }}
        .dot-danger {{ background-color: {COLOR_DANGER}; }}
        .sidebar-alert-count {{
            font-weight: 600;
            color: {TEXT_PRIMARY};
            font-variant-numeric: tabular-nums;
        }}

        /* Page Header */
        .saas-page-header {{
            display: flex;
            flex-wrap: wrap;
            align-items: flex-end;
            justify-content: space-between;
            gap: 1rem;
            padding-bottom: 1.15rem;
            margin-bottom: 1.35rem;
            border-bottom: 1px solid {BORDER_SUBTLE};
        }}
        .saas-page-title {{
            font-size: 1.65rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            color: {TEXT_PRIMARY};
            line-height: 1.2;
            margin: 0;
        }}
        .saas-page-subtitle {{
            font-size: 0.90rem;
            color: {TEXT_SECONDARY};
            margin-top: 0.35rem;
        }}
        .saas-date-pill {{
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            padding: 0.42rem 0.85rem;
            border-radius: 999px;
            background-color: {BG_CARD};
            border: 1px solid {BORDER_SUBTLE};
            color: {TEXT_SECONDARY};
            font-size: 0.80rem;
            font-weight: 500;
            white-space: nowrap;
        }}
        .saas-date-pill strong {{
            color: {ACCENT_MINT};
            font-weight: 600;
        }}

        /* KPI Cards */
        .kpi-card {{
            background-color: {BG_CARD};
            border: 1px solid {BORDER_SUBTLE};
            border-radius: 12px;
            padding: 1.05rem 1.15rem;
            box-shadow: 0 4px 18px rgba(0, 0, 0, 0.24);
            transition: border-color 0.15s ease, background-color 0.15s ease;
            height: 100%;
        }}
        .kpi-card:hover {{
            border-color: rgba(16, 185, 129, 0.38);
            background-color: {BG_CARD_ELEVATED};
        }}
        .kpi-top {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 0.70rem;
        }}
        .kpi-label {{
            font-size: 0.80rem;
            font-weight: 500;
            color: {TEXT_SECONDARY};
            letter-spacing: 0.01em;
        }}
        .kpi-icon {{
            width: 32px;
            height: 32px;
            border-radius: 8px;
            display: flex;
            align-items: center;
            justify-content: center;
        }}
        .kpi-icon-emerald {{
            background: rgba(16, 185, 129, 0.14);
            color: {ACCENT_MINT};
            border: 1px solid rgba(16, 185, 129, 0.28);
        }}
        .kpi-icon-warning {{
            background: rgba(245, 158, 11, 0.14);
            color: {COLOR_WARNING};
            border: 1px solid rgba(245, 158, 11, 0.28);
        }}
        .kpi-icon-danger {{
            background: rgba(239, 68, 68, 0.14);
            color: {COLOR_DANGER};
            border: 1px solid rgba(239, 68, 68, 0.28);
        }}
        .kpi-icon-neutral {{
            background: rgba(148, 163, 157, 0.12);
            color: {TEXT_PRIMARY};
            border: 1px solid {BORDER_SUBTLE};
        }}
        .kpi-value {{
            font-size: 1.55rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            color: {TEXT_PRIMARY};
            font-variant-numeric: tabular-nums;
            line-height: 1.2;
            margin-bottom: 0.42rem;
        }}
        .kpi-sub {{
            font-size: 0.78rem;
            color: {TEXT_SECONDARY};
            line-height: 1.3;
        }}
        .kpi-sub-emerald {{ color: {ACCENT_MINT}; }}
        .kpi-sub-warning {{ color: {COLOR_WARNING}; }}
        .kpi-sub-danger {{ color: {COLOR_DANGER}; }}

        /* Section Card & Strip */
        .section-heading {{
            font-size: 1.02rem;
            font-weight: 600;
            color: {TEXT_PRIMARY};
            letter-spacing: -0.01em;
            margin: 0.25rem 0 0.15rem 0;
        }}
        .section-caption {{
            font-size: 0.80rem;
            color: {TEXT_SECONDARY};
            margin-bottom: 0.75rem;
        }}
        .mini-stat-strip {{
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 0.75rem;
            margin: 0.95rem 0 1.25rem 0;
        }}
        .mini-stat {{
            background-color: {BG_CARD};
            border: 1px solid {BORDER_SUBTLE};
            border-radius: 10px;
            padding: 0.65rem 0.9rem;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 0.5rem;
        }}
        .mini-stat-label {{
            font-size: 0.78rem;
            color: {TEXT_SECONDARY};
        }}
        .mini-stat-val {{
            font-size: 0.92rem;
            font-weight: 700;
            font-variant-numeric: tabular-nums;
        }}

        /* Status Badges */
        .badge-row {{
            display: flex;
            flex-wrap: wrap;
            gap: 0.5rem;
            margin: 0.4rem 0 0.85rem 0;
        }}
        .saas-badge {{
            display: inline-flex;
            align-items: center;
            gap: 0.35rem;
            padding: 0.24rem 0.65rem;
            border-radius: 999px;
            font-size: 0.75rem;
            font-weight: 600;
            border: 1px solid;
        }}
        .badge-emerald {{
            background: rgba(16, 185, 129, 0.12);
            color: {ACCENT_MINT};
            border-color: rgba(16, 185, 129, 0.32);
        }}
        .badge-warning {{
            background: rgba(245, 158, 11, 0.12);
            color: #FBBF24;
            border-color: rgba(245, 158, 11, 0.32);
        }}
        .badge-danger {{
            background: rgba(239, 68, 68, 0.12);
            color: #F87171;
            border-color: rgba(239, 68, 68, 0.32);
        }}
        .badge-neutral {{
            background: rgba(148, 163, 157, 0.10);
            color: {TEXT_SECONDARY};
            border-color: {BORDER_SUBTLE};
        }}

        /* Summary Panel */
        .summary-panel {{
            background-color: {BG_CARD};
            border: 1px solid {BORDER_SUBTLE};
            border-radius: 12px;
            padding: 1.05rem 1.2rem;
            margin-bottom: 0.85rem;
        }}
        .summary-row {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 0.38rem 0;
            font-size: 0.88rem;
            border-bottom: 1px solid rgba(34, 48, 41, 0.55);
        }}
        .summary-row:last-child {{
            border-bottom: none;
        }}
        .summary-key {{
            color: {TEXT_SECONDARY};
        }}
        .summary-val {{
            color: {TEXT_PRIMARY};
            font-weight: 600;
            font-variant-numeric: tabular-nums;
        }}

        /* Native Streamlit Component Polish */
        [data-testid="stMetric"] {{
            background-color: {BG_CARD};
            border: 1px solid {BORDER_SUBTLE};
            border-radius: 12px;
            padding: 0.9rem 1.05rem;
            box-shadow: 0 2px 12px rgba(0, 0, 0, 0.20);
        }}
        [data-testid="stMetricLabel"] {{
            color: {TEXT_SECONDARY};
            font-size: 0.80rem;
        }}
        [data-testid="stMetricValue"] {{
            color: {TEXT_PRIMARY};
            font-weight: 700;
            font-variant-numeric: tabular-nums;
        }}

        [data-testid="stVerticalBlockBorderWrapper"] {{
            background-color: {BG_CARD};
            border-color: {BORDER_SUBTLE} !important;
            border-radius: 12px !important;
        }}

        [data-testid="stForm"] {{
            background-color: {BG_CARD};
            border: 1px solid {BORDER_SUBTLE};
            border-radius: 12px;
            padding: 1.25rem;
        }}

        [data-testid="stExpander"] {{
            background-color: {BG_CARD};
            border: 1px solid {BORDER_SUBTLE};
            border-radius: 10px;
        }}

        [data-testid="stDataFrame"] {{
            border: 1px solid {BORDER_SUBTLE};
            border-radius: 10px;
            overflow: hidden;
        }}

        /* Buttons */
        .stButton > button,
        .stDownloadButton > button,
        .stFormSubmitButton > button {{
            border-radius: 8px;
            font-weight: 600;
            font-size: 0.86rem;
            padding: 0.48rem 0.95rem;
            transition: all 0.15s ease;
            border: 1px solid {BORDER_SUBTLE};
            background-color: {BG_CARD};
            color: {TEXT_PRIMARY};
        }}
        .stButton > button:hover,
        .stDownloadButton > button:hover,
        .stFormSubmitButton > button:hover {{
            border-color: {ACCENT_EMERALD};
            color: {ACCENT_MINT};
            background-color: {BG_CARD_ELEVATED};
        }}
        .stButton > button[kind="primary"],
        .stFormSubmitButton > button[kind="primary"] {{
            background-color: {ACCENT_EMERALD};
            border-color: {ACCENT_EMERALD};
            color: #052016;
        }}
        .stButton > button[kind="primary"]:hover,
        .stFormSubmitButton > button[kind="primary"]:hover {{
            background-color: {ACCENT_MINT};
            border-color: {ACCENT_MINT};
            color: #041A12;
        }}

        /* Inputs */
        [data-baseweb="input"] > div,
        [data-baseweb="select"] > div,
        [data-baseweb="base-input"] > div {{
            background-color: {BG_SIDEBAR} !important;
            border-color: {BORDER_SUBTLE} !important;
            border-radius: 8px !important;
            color: {TEXT_PRIMARY} !important;
        }}
        [data-baseweb="input"] > div:focus-within,
        [data-baseweb="select"] > div:focus-within {{
            border-color: {ACCENT_EMERALD} !important;
            box-shadow: 0 0 0 1px rgba(16, 185, 129, 0.35) !important;
        }}

        /* Tabs */
        [data-baseweb="tab-list"] {{
            gap: 0.4rem;
            border-bottom: 1px solid {BORDER_SUBTLE};
            padding-bottom: 0.15rem;
        }}
        [data-baseweb="tab"] {{
            border-radius: 8px 8px 0 0;
            padding: 0.5rem 0.95rem;
            color: {TEXT_SECONDARY};
            font-weight: 500;
            font-size: 0.88rem;
        }}
        [aria-selected="true"][data-baseweb="tab"] {{
            color: {ACCENT_MINT} !important;
            background-color: rgba(16, 185, 129, 0.08);
        }}
        [data-baseweb="tab-highlight"] {{
            background-color: {ACCENT_EMERALD} !important;
        }}

        hr {{
            border-color: {BORDER_SUBTLE};
            margin: 1.35rem 0;
        }}

        @media (max-width: 900px) {{
            .block-container {{
                padding-left: 1rem;
                padding-right: 1rem;
            }}
            .mini-stat-strip {{
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }}
        }}
        @media (max-width: 520px) {{
            .mini-stat-strip {{
                grid-template-columns: 1fr;
            }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(
    title: str,
    subtitle: str,
    badge_label: Optional[str] = None,
) -> None:
    """Render a consistent SaaS page header with current date pill."""
    today_label = date.today().strftime("%a, %b %d, %Y")
    badge_html = (
        f'<span class="saas-badge badge-emerald">{html.escape(badge_label)}</span>'
        if badge_label
        else ""
    )
    st.markdown(
        f"""
        <div class="saas-page-header">
            <div>
                <h1 class="saas-page-title">{html.escape(title)}</h1>
                <div class="saas-page-subtitle">{html.escape(subtitle)}</div>
            </div>
            <div style="display:flex;align-items:center;gap:0.6rem;flex-wrap:wrap;">
                {badge_html}
                <div class="saas-date-pill">
                    <span>Date</span>
                    <strong>{html.escape(today_label)}</strong>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(
    label: str,
    value: str,
    subtitle: str,
    icon: str = "package",
    tone: str = "emerald",
) -> None:
    """Render a dark-themed KPI card with icon, metric value, and secondary context."""
    svg = _ICONS_SVG.get(icon, _ICONS_SVG["package"])
    icon_cls = f"kpi-icon kpi-icon-{tone}" if tone in ("emerald", "warning", "danger", "neutral") else "kpi-icon kpi-icon-emerald"
    sub_cls = f"kpi-sub kpi-sub-{tone}" if tone in ("emerald", "warning", "danger") else "kpi-sub"
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-top">
                <span class="kpi-label">{html.escape(label)}</span>
                <span class="{icon_cls}">{svg}</span>
            </div>
            <div class="kpi-value">{html.escape(value)}</div>
            <div class="{sub_cls}">{html.escape(subtitle)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_section_header(title: str, caption: Optional[str] = None) -> None:
    """Render a clean section title and optional muted subtitle."""
    cap_html = f'<div class="section-caption">{html.escape(caption)}</div>' if caption else ""
    st.markdown(
        f'<div class="section-heading">{html.escape(title)}</div>{cap_html}',
        unsafe_allow_html=True,
    )


def apply_dark_plotly_theme(
    fig: go.Figure,
    *,
    height: int = 350,
    xaxis_title: str = "",
    yaxis_title: str = "",
    show_legend: bool = True,
) -> go.Figure:
    """Apply consistent dark charcoal & emerald styling to any Plotly figure."""
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            family="Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif",
            color="#D6DDD9",
            size=12,
        ),
        height=height,
        margin=dict(l=12, r=12, t=28, b=16),
        xaxis_title=xaxis_title,
        yaxis_title=yaxis_title,
        showlegend=show_legend,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            bgcolor="rgba(0,0,0,0)",
            font=dict(size=11, color=TEXT_SECONDARY),
        ),
        hoverlabel=dict(
            bgcolor=BG_CARD_ELEVATED,
            bordercolor=BORDER_SUBTLE,
            font=dict(color=TEXT_PRIMARY, size=12),
        ),
    )
    fig.update_xaxes(
        showgrid=False,
        zeroline=False,
        linecolor=BORDER_SUBTLE,
        tickfont=dict(color=TEXT_SECONDARY, size=11),
        title_font=dict(color=TEXT_SECONDARY, size=11),
    )
    fig.update_yaxes(
        gridcolor="rgba(148, 163, 157, 0.10)",
        zeroline=False,
        linecolor=BORDER_SUBTLE,
        tickfont=dict(color=TEXT_SECONDARY, size=11),
        title_font=dict(color=TEXT_SECONDARY, size=11),
    )
    return fig
