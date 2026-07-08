import argparse
import sqlite3
from pathlib import Path

"""Synthetic database generator (augmented version).

This version expands the schema that was used in the simple environment so
that an agent has to reason across multiple tables (and potentially
distractors) to retrieve the information that eventually leads to the
percentage calculation.

Schema overview
===============
1. obligation_categories
   ---------------------
   Holds the high-level obligation category names (e.g. "other long-term
   liabilities").  Primary key: category_id.

2. obligation_totals
   -----------------
   Stores *total* amounts (in millions) for each obligation category per
   fiscal year.  The value that matters for the current task is the 2013
   total for the category "other long-term liabilities" (1,496).

3. liability_components
   --------------------
   Breaks every obligation category down into named components (also in
   millions) for a given fiscal year.  One of those components is
   "Pension & Post-retirement Plans" amounting to 62 (the numerator in the
   percentage we ultimately need).  Numerous unrelated components are also
   inserted as noise so that an uninformed agent may follow the wrong path.

4. (Noise) extra_tables
   --------------------
   A couple of additional tables unrelated to the main calculation are
   created purely to increase the search space.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # 1. Obligation categories (lookup table)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS obligation_categories (
            category_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        )
        """
    )

    # 2. Totals per category & year (value we need is here)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS obligation_totals (
            total_id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            total_amount_mil INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES obligation_categories(category_id)
        )
        """
    )

    # 3. Components that sum (or contribute) to the totals
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS liability_components (
            component_id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            component_name TEXT NOT NULL,
            amount_mil INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES obligation_categories(category_id)
        )
        """
    )

    # 4. A completely irrelevant table used as distraction
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS market_forecasts (
            forecast_id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER,
            analyst TEXT,
            forecast_text TEXT
        )
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert obligation categories ----------------------------------------------------------------
    categories = [
        "operating lease obligations",
        "capital purchase obligations",
        "other purchase obligations and commitments",
        "long-term debt obligations",
        "other long-term liabilities",
    ]
    for name in categories:
        cur.execute(
            "INSERT OR IGNORE INTO obligation_categories (name) VALUES (?)", (name,)
        )

    # Helper to fetch category_id quickly
    def get_cat_id(cat_name: str) -> int:
        row = cur.execute(
            "SELECT category_id FROM obligation_categories WHERE name = ?", (cat_name,)
        ).fetchone()
        return row[0]

    # Obligation totals for fiscal year 2013 -------------------------------------------------------
    totals_data = {
        "operating lease obligations": 870,
        "capital purchase obligations": 5503,
        "other purchase obligations and commitments": 1859,
        "long-term debt obligations": 22372,
        "other long-term liabilities": 1496,  # <– whole amount we care about
    }
    for cat_name, amount in totals_data.items():
        cur.execute(
            """
            INSERT OR IGNORE INTO obligation_totals (category_id, fiscal_year, total_amount_mil)
            VALUES (?, ?, ?)
            """,
            (get_cat_id(cat_name), 2013, amount),
        )

    # Liability components ------------------------------------------------------------------------
    # Components for the target category (other long-term liabilities)
    target_components = [
        ("Pension & Post-retirement Plans", 62),      # Numerator we need
        ("Asset Retirement Obligations", 350),
        ("Deferred Revenue", 400),
        ("Environmental Liabilities", 200),
        ("Miscellaneous Other", 484),  # Sum to 1,496 in total
    ]
    for comp_name, amt in target_components:
        cur.execute(
            """
            INSERT INTO liability_components (category_id, fiscal_year, component_name, amount_mil)
            VALUES (?, ?, ?, ?)
            """,
            (get_cat_id("other long-term liabilities"), 2013, comp_name, amt),
        )

    # Add a bunch of irrelevant components for other categories to act as noise --------------------
    noise_components = [
        ("operating lease obligations", "Office Space Leases", 450),
        ("operating lease obligations", "Equipment Leases", 420),
        ("capital purchase obligations", "FAB Construction", 3000),
        ("capital purchase obligations", "Equipment Purchases", 2503),
        ("long-term debt obligations", "Senior Notes", 15000),
        ("long-term debt obligations", "Convertible Debt", 7372),
    ]
    for cat_name, comp_name, amt in noise_components:
        cur.execute(
            "INSERT INTO liability_components (category_id, fiscal_year, component_name, amount_mil) VALUES (?, ?, ?, ?)",
            (get_cat_id(cat_name), 2013, comp_name, amt),
        )

    # Populate completely irrelevant market_forecasts table ----------------------------------------
    forecasts = [
        (2013, "Analyst A", "Expect steady growth in semiconductor demand."),
        (2014, "Analyst B", "Potential headwinds due to macroeconomic factors."),
    ]
    cur.executemany(
        "INSERT INTO market_forecasts (fiscal_year, analyst, forecast_text) VALUES (?, ?, ?)",
        forecasts,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite database will be saved.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # Start fresh for deterministic generation

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
