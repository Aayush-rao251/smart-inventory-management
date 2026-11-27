# Smart Inventory Management System

A modular retail inventory, point-of-sale, financial reporting, and demand-based reorder management application built with **Python**, **Streamlit**, **SQLite**, **Pandas**, and **Plotly**.

## Features

1. **Executive Dashboard**: Live KPIs for total products, units in stock, stock value (cost & retail), sales revenue, gross profit, margin %, and active inventory alerts.
2. **Product Catalog CRUD & Search**: Add, edit, delete, and search products by name, category, or supplier with stock and expiry filters.
3. **Comprehensive Product Details**: Tracks name, category, quantity, purchase price, selling price, supplier, optional expiry date, and minimum stock threshold.
4. **Atomic Sales Recording & Stock Protection**: Recording single-item or multi-item cart sales automatically reduces inventory in an atomic SQLite transaction and blocks sales when available stock is insufficient (enforced in both service logic and SQLite `CHECK (quantity >= 0)` constraints).
5. **Low-Stock & Expiry Alerts**: Flags out-of-stock (`0`), low-stock (`<= minimum_stock`), expired, expiring within 7 days, and expiring within 30 days.
6. **Accurate Financial Calculations**: Snapshots unit purchase and selling prices at the time of each sale for accurate historical `revenue`, `cost`, `gross_profit`, and `profit_margin_%`.
7. **Sales History & Date-Wise Reports**: Filterable sales ledger and daily aggregated sales/profit reports.
8. **Interactive Charts**: Plotly visualizations for daily revenue/cost/profit, category stock valuation, category revenue share, top products, and reorder quantities.
9. **Reorder Suggestions (with Explicit Assumptions)**: Configurable lookback window, supplier lead time, and target coverage days with transparent formulas and assumptions.
10. **CSV Exports**: One-click CSV downloads for filtered/all products, filtered/all sales, date-wise sales summaries, and reorder recommendations.
11. **Sample Demonstration Data**: Seeds realistic small retail store inventory and 30-day sales history relative to the current date, with sidebar reset/clear controls.

## Project Structure

```text
smart-inventory-management/
├── app.py                          # Main Streamlit application & sidebar navigation
├── requirements.txt                # Python dependencies
├── README.md                       # Project documentation
├── .gitignore                      # Excludes .venv, *.db, caches, exports
├── src/
│   ├── config.py                   # App paths, defaults, and constants
│   ├── database.py                 # SQLite connection, schema, constraints, transactions
│   ├── exceptions.py               # Domain exception classes
│   ├── models.py                   # Product and Sale dataclasses
│   ├── validators.py               # Input validation helpers
│   ├── services/
│   │   ├── inventory_service.py    # Product CRUD, search, valuation, alert classification
│   │   ├── sales_service.py        # Atomic sales deduction, history, date-wise reports
│   │   ├── analytics_service.py    # KPIs, chart summaries, reorder calculations
│   │   └── seed_service.py         # Demo dataset seeder and database clear utility
│   └── ui/
│       ├── styles.py               # Custom CSS & currency formatting
│       ├── dashboard_page.py       # Dashboard KPIs, charts, alert preview
│       ├── inventory_page.py       # Product catalog, search, add/edit/delete, CSV export
│       ├── sales_page.py           # Single/cart sales, history, date-wise reports, charts
│       └── alerts_reorder_page.py  # Low-stock, expiry alerts, and reorder suggestions
└── tests/
    ├── conftest.py                 # Isolated temporary SQLite DB fixture
    ├── test_validators.py          # Validation tests
    ├── test_inventory_service.py   # Inventory CRUD, search, expiry & stock alerts tests
    ├── test_sales_service.py       # Atomic sale, insufficient stock & report tests
    └── test_analytics_service.py   # Dashboard KPIs, reorder math & seeding tests
```

## Setup & Run Instructions (Windows PowerShell)

1. **Create and activate a virtual environment**:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
2. **Install dependencies**:
   ```powershell
   python -m pip install -r requirements.txt
   ```
3. **Run the automated test suite**:
   ```powershell
   .\.venv\Scripts\python.exe -m pytest -v
   ```
4. **Launch the Streamlit application**:
   ```powershell
   .\.venv\Scripts\python.exe -m streamlit run app.py
   ```
   Then open the local URL printed by Streamlit (typically `http://localhost:8501`).

## Reorder Suggestion Assumptions

- **Average Daily Demand** = `(Units sold in lookback window) / lookback_days`
- **Uniform Demand**: Assumes recent daily sales rate continues steadily over the replenishment cycle.
- **Reorder Point** = `ceil(Avg Daily Sales × lead_time_days) + minimum_stock`
- **Target Stock** = `max(minimum_stock, ceil(Avg Daily Sales × (lead_time_days + coverage_days)) + minimum_stock)` for active items, or `minimum_stock` when recent sales are zero.
- **Suggested Order Qty** = `max(0, Target Stock - Current Stock)` when `Current Stock <= Reorder Point`.
- Assumes no open/in-transit purchase orders and ignores supplier minimum order quantities (MOQ).
