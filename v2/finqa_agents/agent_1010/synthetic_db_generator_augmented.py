import argparse
import sqlite3
import random

"""
Augmented Synthetic Database Generator
--------------------------------------
This version intentionally introduces a richer schema and plenty of distracting
rows so that an agent has to rely on the appropriate abstractions (tools) in
order to retrieve the correct information.

Schema (augmented version)
==========================
1. years
   - year INTEGER PRIMARY KEY
   - notes TEXT (arbitrary noise / metadata)

2. expense_categories
   - category_id INTEGER PRIMARY KEY
   - category_name TEXT UNIQUE               -- e.g. "operating_lease_rental"
   - accounting_code TEXT                    -- extra noise

3. expense_records
   - year INTEGER REFERENCES years(year)
   - category_id INTEGER REFERENCES expense_categories(category_id)
   - amount_million REAL NOT NULL            -- amount expressed in million USD
   - currency TEXT DEFAULT 'USD'             -- always USD, just noise
   - PRIMARY KEY (year, category_id)

The data relevant to the question live in the combination where:
    category_name == "operating_lease_rental"
    year IN (2007, 2008, 2009)
with values 26.6, 49.0 and 57.2 respectively.
Other categories/years are filled with random values to mislead brute-force
exploration strategies.
"""

def create_connection(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def create_schema(conn: sqlite3.Connection):
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS years (
            year INTEGER PRIMARY KEY,
            notes TEXT
        );

        CREATE TABLE IF NOT EXISTS expense_categories (
            category_id INTEGER PRIMARY KEY,
            category_name TEXT UNIQUE NOT NULL,
            accounting_code TEXT
        );

        CREATE TABLE IF NOT EXISTS expense_records (
            year INTEGER NOT NULL REFERENCES years(year),
            category_id INTEGER NOT NULL REFERENCES expense_categories(category_id),
            amount_million REAL NOT NULL,
            currency TEXT DEFAULT 'USD',
            PRIMARY KEY (year, category_id)
        );
        """
    )
    conn.commit()

def seed_years(conn: sqlite3.Connection, start: int = 2000, end: int = 2015):
    rows = [(y, f"fiscal year {y}") for y in range(start, end + 1)]
    conn.executemany("INSERT OR IGNORE INTO years(year, notes) VALUES (?, ?);", rows)
    conn.commit()

def seed_categories(conn: sqlite3.Connection):
    categories = [
        (1, "operating_lease_rental", "OLR"),   # THE relevant category
        (2, "finance_lease_interest", "FLI"),
        (3, "maintenance_cost", "MNT"),
        (4, "utilities", "UTL"),
        (5, "logistics", "LOG"),
    ]
    conn.executemany(
        "INSERT OR IGNORE INTO expense_categories(category_id, category_name, accounting_code) VALUES (?, ?, ?);",
        categories,
    )
    conn.commit()

def _rnd(low: float = 5.0, high: float = 120.0) -> float:
    """Return a random float with one decimal point."""
    return round(random.uniform(low, high), 1)

def seed_expense_records(conn: sqlite3.Connection):
    # Insert random expenses for all categories/years first (noise)
    random_rows = []
    for year in range(2000, 2016):
        for cat_id in range(1, 6):  # 5 categories
            # We'll fill with random noise, will overwrite relevant rows later
            random_rows.append((year, cat_id, _rnd(), "USD"))
    conn.executemany(
        "INSERT OR REPLACE INTO expense_records(year, category_id, amount_million, currency) VALUES (?, ?, ?, ?);",
        random_rows,
    )

    # Overwrite with the correct operating lease rental numbers for 2007-2009
    correct_values = [
        (2007, 1, 26.6),
        (2008, 1, 49.0),
        (2009, 1, 57.2),
    ]
    conn.executemany(
        "INSERT OR REPLACE INTO expense_records(year, category_id, amount_million, currency) VALUES (?, ?, ?, 'USD');",
        correct_values,
    )

    conn.commit()

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_schema(conn)
        seed_years(conn)
        seed_categories(conn)
        seed_expense_records(conn)
    finally:
        conn.close()

if __name__ == "__main__":
    main()
