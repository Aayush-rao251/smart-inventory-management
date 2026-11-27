"""Sample demonstration data seeding and database reset utilities."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Optional

from src.database import PathLike, init_db, is_database_empty, transaction
from src.models import ProductInput, SaleInput
from src.services.inventory_service import add_product
from src.services.sales_service import record_sale


def clear_database(db_path: Optional[PathLike] = None) -> None:
    """Remove all products and sales rows while preserving the schema."""
    init_db(db_path)
    with transaction(db_path) as conn:
        conn.execute("DELETE FROM sales;")
        conn.execute("DELETE FROM products;")
        conn.execute("DELETE FROM sqlite_sequence WHERE name IN ('products', 'sales');")


def seed_sample_data(
    *,
    today: Optional[date] = None,
    reset_existing: bool = True,
    db_path: Optional[PathLike] = None,
) -> tuple[int, int]:
    """Populate realistic small retail shop products and 30-day sales history.

    Dates are anchored to `today` so expiry alerts (expired, <=7 days, <=30 days)
    and historical sales charts always showcase live scenarios.
    """
    init_db(db_path)
    ref_date = today or date.today()

    if reset_existing:
        clear_database(db_path=db_path)
    elif not is_database_empty(db_path=db_path):
        return 0, 0

    # Initial stock intentionally accounts for sample historical sales below so
    # remaining stock demonstrates healthy, low-stock, out-of-stock, and expiry states.
    sample_products = [
        ProductInput("Whole Milk 1L", "Dairy & Bakery", 44, 1.40, 2.25, "Meadow Dairy Co.", (ref_date + timedelta(days=4)).isoformat(), 15),
        ProductInput("Artisan Sourdough Loaf", "Dairy & Bakery", 18, 2.10, 3.90, "Sunrise Bakers", (ref_date + timedelta(days=2)).isoformat(), 10),
        ProductInput("Greek Yogurt 500g", "Dairy & Bakery", 9, 1.95, 3.40, "Meadow Dairy Co.", (ref_date - timedelta(days=3)).isoformat(), 8),
        ProductInput("Aged Cheddar 250g", "Dairy & Bakery", 28, 3.20, 5.50, "Meadow Dairy Co.", (ref_date + timedelta(days=22)).isoformat(), 10),
        ProductInput("Arabica Ground Coffee 250g", "Beverages", 40, 4.50, 7.95, "RoastCraft Supply", (ref_date + timedelta(days=180)).isoformat(), 12),
        ProductInput("Sparkling Mineral Water 500ml", "Beverages", 95, 0.45, 1.25, "PureSpring Wholesale", (ref_date + timedelta(days=240)).isoformat(), 25),
        ProductInput("Cold Pressed Orange Juice 1L", "Beverages", 22, 2.30, 4.20, "Orchard Fresh", (ref_date + timedelta(days=6)).isoformat(), 12),
        ProductInput("Green Tea Bags (25pk)", "Beverages", 30, 1.80, 3.50, "RoastCraft Supply", (ref_date + timedelta(days=300)).isoformat(), 10),
        ProductInput("Organic Basmati Rice 2kg", "Groceries", 42, 3.60, 6.40, "Harvest Grain Ltd.", (ref_date + timedelta(days=365)).isoformat(), 12),
        ProductInput("Extra Virgin Olive Oil 500ml", "Groceries", 24, 5.80, 9.90, "Mediterranean Imports", (ref_date + timedelta(days=270)).isoformat(), 8),
        ProductInput("Rolled Oats 1kg", "Groceries", 18, 1.70, 3.25, "Harvest Grain Ltd.", (ref_date + timedelta(days=19)).isoformat(), 10),
        ProductInput("Sea Salt Kettle Chips 150g", "Snacks", 55, 1.15, 2.50, "CrunchTime Foods", (ref_date + timedelta(days=25)).isoformat(), 18),
        ProductInput("Dark Chocolate Bar 100g", "Snacks", 36, 1.60, 3.20, "CocoaWorks", (ref_date + timedelta(days=90)).isoformat(), 12),
        ProductInput("Roasted Almonds 200g", "Snacks", 14, 3.40, 5.95, "CrunchTime Foods", (ref_date - timedelta(days=1)).isoformat(), 10),
        ProductInput("Herbal Hand Wash 300ml", "Personal Care", 26, 2.00, 4.10, "CleanLiving Dist.", (ref_date + timedelta(days=400)).isoformat(), 10),
        ProductInput("Bamboo Toothbrush", "Personal Care", 32, 0.95, 2.40, "CleanLiving Dist.", None, 12),
        ProductInput("Microfiber Dish Cloths (3pk)", "Household", 20, 1.85, 3.95, "HomeEssentials Co.", None, 8),
        ProductInput("AA Alkaline Batteries (4pk)", "Household", 12, 2.20, 4.75, "VoltMax Distributors", (ref_date + timedelta(days=730)).isoformat(), 10),
        ProductInput("A5 Ruled Notebook", "Stationery", 25, 1.50, 3.60, "PaperTrail Wholesale", None, 10),
    ]

    product_ids: dict[str, int] = {}
    for prod_input in sample_products:
        created = add_product(prod_input, db_path=db_path)
        product_ids[created.name] = created.id

    # Spread sales over the last 28 days for realistic trends and velocity calculations.
    sale_schedule: list[tuple[str, int, int, str]] = [
        ("Whole Milk 1L", 6, 25, "Morning rush"),
        ("Whole Milk 1L", 7, 18, "Weekly restock shoppers"),
        ("Whole Milk 1L", 8, 10, "Daily dairy sales"),
        ("Whole Milk 1L", 9, 3, "Walk-in sales"),
        ("Whole Milk 1L", 6, 0, "Today counter sales"),
        ("Artisan Sourdough Loaf", 4, 21, "Weekend bakery batch"),
        ("Artisan Sourdough Loaf", 5, 11, "Morning bakery"),
        ("Artisan Sourdough Loaf", 4, 2, "Counter sales"),
        ("Greek Yogurt 500g", 4, 22, "Breakfast combo"),
        ("Greek Yogurt 500g", 3, 14, "Retail sale"),
        ("Aged Cheddar 250g", 3, 19, "Deli purchase"),
        ("Aged Cheddar 250g", 4, 5, "Weekend shoppers"),
        ("Arabica Ground Coffee 250g", 5, 26, "Pantry restock"),
        ("Arabica Ground Coffee 250g", 6, 15, "Coffee promo"),
        ("Arabica Ground Coffee 250g", 5, 4, "Repeat customers"),
        ("Sparkling Mineral Water 500ml", 12, 24, "Event pack"),
        ("Sparkling Mineral Water 500ml", 14, 12, "Warm afternoon"),
        ("Sparkling Mineral Water 500ml", 10, 1, "Grab & go"),
        ("Cold Pressed Orange Juice 1L", 5, 16, "Breakfast rush"),
        ("Cold Pressed Orange Juice 1L", 6, 7, "Weekend brunch"),
        ("Cold Pressed Orange Juice 1L", 6, 1, "Walk-in sales"),
        ("Green Tea Bags (25pk)", 4, 20, "Tea shelf"),
        ("Green Tea Bags (25pk)", 3, 6, "Afternoon sale"),
        ("Organic Basmati Rice 2kg", 6, 23, "Household staple"),
        ("Organic Basmati Rice 2kg", 5, 9, "Bulk buyer"),
        ("Extra Virgin Olive Oil 500ml", 3, 17, "Cooking essentials"),
        ("Extra Virgin Olive Oil 500ml", 4, 4, "Grocery basket"),
        ("Rolled Oats 1kg", 5, 13, "Breakfast staple"),
        ("Rolled Oats 1kg", 6, 2, "Morning shoppers"),
        ("Sea Salt Kettle Chips 150g", 10, 20, "Movie night snacks"),
        ("Sea Salt Kettle Chips 150g", 12, 8, "Weekend rush"),
        ("Sea Salt Kettle Chips 150g", 9, 0, "Impulse checkout"),
        ("Dark Chocolate Bar 100g", 6, 15, "Checkout display"),
        ("Dark Chocolate Bar 100g", 5, 3, "Gift basket"),
        ("Roasted Almonds 200g", 4, 18, "Healthy snack"),
        ("Roasted Almonds 200g", 4, 6, "Counter sale"),
        ("Herbal Hand Wash 300ml", 4, 14, "Home refill"),
        ("Bamboo Toothbrush", 5, 11, "Personal care"),
        ("Microfiber Dish Cloths (3pk)", 4, 10, "Cleaning supplies"),
        ("AA Alkaline Batteries (4pk)", 6, 12, "Electronics aisle"),
        ("AA Alkaline Batteries (4pk)", 6, 2, "Sold out last units"),
        ("A5 Ruled Notebook", 5, 9, "Back-to-school"),
    ]

    sales_created = 0
    for prod_name, qty, days_ago, notes in sale_schedule:
        sold_dt = f"{(ref_date - timedelta(days=days_ago)).isoformat()} 14:30:00"
        record_sale(
            SaleInput(
                product_id=product_ids[prod_name],
                quantity_sold=qty,
                sold_at=sold_dt,
                notes=notes,
            ),
            db_path=db_path,
        )
        sales_created += 1

    return len(sample_products), sales_created


def ensure_sample_data_if_empty(db_path: Optional[PathLike] = None) -> bool:
    """Seed demonstration data once if the database has zero products and sales."""
    if is_database_empty(db_path=db_path):
        seed_sample_data(reset_existing=False, db_path=db_path)
        return True
    return False
