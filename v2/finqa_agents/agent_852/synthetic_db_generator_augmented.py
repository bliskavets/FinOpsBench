"""
synthetic_db_generator_augmented.py
-------------------------------------------------
Creates a *richer* SQLite database than the minimal version.  The goal is to
introduce additional tables, relationships and a certain amount of distracting
records so that an agent must follow a precise multi-hop chain of reasoning to
reach the correct numbers.

Schema
======
1. categories
   - category_id INTEGER PRIMARY KEY
   - code TEXT UNIQUE            -- e.g. "AFS", "HTM", "TRD" (trading)
   - description TEXT

2. yearly_amounts
   - amount_id INTEGER PRIMARY KEY
   - year INTEGER NOT NULL
   - category_id INTEGER NOT NULL REFERENCES categories(category_id)
   - amount INTEGER NOT NULL        -- numeric figure, stored in *thousands* of USD
   - unit TEXT NOT NULL DEFAULT 'USD_thousands'

3. units_conversion   (helper table so the correct tool can convert units)
   - unit TEXT PRIMARY KEY
   - multiplier INTEGER       -- multiply stored amount by this to get USD

Data Highlights
---------------
• For 2017 the AFS amount (219,345 millions) and HTM amount (47,927 millions)
  are inserted.  They are stored in *thousands* (so 219_345_000 and 47_927_000)
  to require one extra hop: a conversion from thousands to millions.
• Additional misleading rows (other categories and years) are inserted.

The DB is saved to the path provided via `--output` (defaults to
`synthetic_finance.db`).
"""

import argparse
import sqlite3
from pathlib import Path

# --------------------------------------------------------------------------
# CONSTANT DATA
# --------------------------------------------------------------------------
CATEGORIES = [
    (1, "AFS", "Available-for-Sale investment securities"),
    (2, "HTM", "Held-to-Maturity investment securities"),
    (3, "TRD", "Trading securities – *irrelevant for this task*"),
]

# year, category_code, amount_in_millions
AMOUNTS_MILLIONS = [
    # Relevant rows
    (2017, "AFS", 219_345),
    (2017, "HTM", 47_927),
    # Noise rows
    (2017, "TRD", 12_500),
    (2016, "AFS", 226_892),
    (2016, "HTM", 51_358),
    (2015, "AFS", 264_758),
    (2015, "HTM", 50_044),
]

# Units conversion table: from stored unit to multiplier that converts to USD
UNITS_CONV = [
    ("USD_thousands", 1_000),
    ("USD_millions", 1_000_000),
]

# --------------------------------------------------------------------------
# HELPERS
# --------------------------------------------------------------------------

def create_connection(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def initialize_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS categories (
            category_id INTEGER PRIMARY KEY,
            code TEXT UNIQUE NOT NULL,
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS yearly_amounts (
            amount_id INTEGER PRIMARY KEY,
            year INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount INTEGER NOT NULL,
            unit TEXT NOT NULL DEFAULT 'USD_thousands',
            FOREIGN KEY (category_id) REFERENCES categories(category_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS units_conversion (
            unit TEXT PRIMARY KEY,
            multiplier INTEGER NOT NULL
        );
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Insert categories
    # ------------------------------------------------------------------
    cur.executemany(
        "INSERT OR IGNORE INTO categories (category_id, code, description) VALUES (?,?,?);",
        CATEGORIES,
    )

    # ------------------------------------------------------------------
    # Insert units conversion
    # ------------------------------------------------------------------
    cur.executemany(
        "INSERT OR REPLACE INTO units_conversion (unit, multiplier) VALUES (?,?);",
        UNITS_CONV,
    )

    # ------------------------------------------------------------------
    # Insert yearly amounts (converted to *thousands* for storage)
    # ------------------------------------------------------------------
    rows_to_insert = []
    for year, cat_code, amount_millions in AMOUNTS_MILLIONS:
        # Look-up category_id
        cur.execute("SELECT category_id FROM categories WHERE code = ?;", (cat_code,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Category code '{cat_code}' not found.")
        category_id = row[0]
        # Store as thousands: multiply by 1_000
        amount_thousands = amount_millions * 1_000
        rows_to_insert.append((year, category_id, amount_thousands, "USD_thousands"))

    cur.executemany(
        """
        INSERT INTO yearly_amounts (year, category_id, amount, unit)
        VALUES (?,?,?,?);
        """,
        rows_to_insert,
    )

    conn.commit()


# --------------------------------------------------------------------------
# MAIN ENTRY
# --------------------------------------------------------------------------

def main(db_path: str):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = create_connection(db_path)
    try:
        initialize_schema(conn)
        # Clear existing data for idempotency
        conn.execute("DELETE FROM yearly_amounts;")
        conn.execute("DELETE FROM categories;")
        conn.execute("DELETE FROM units_conversion;")
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored.",
    )
    args = parser.parse_args()
    main(args.output)
