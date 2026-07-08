#!/usr/bin/env python
"""
synthetic_db_generator.py
Step 2 – create a minimal SQLite database that contains the data
needed to answer the question:
    "What is the total square footage of properties charged to SG&A and
     not cost of sales?"

The database schema focuses on real-estate properties and whether their
square footage should be charged to SG&A or to Cost of Sales.  Only the
fields that are required to answer the question are included.

Run with:
    python synthetic_db_generator.py --output synthetic_finance.db
"""
import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Data that will be inserted – distilled from the scenario
# ---------------------------------------------------------------------------
SGA_PROPERTIES = [
    # name, location, square_footage
    ("Store Support Center", "Brentwood, Tennessee", 260_000),
    ("Merchandising Innovation Center", "Nashville, Tennessee", 32_000),
    ("Petsense Corporate Headquarters", "Scottsdale, Arizona", 8_000),
]

COST_OF_SALES_PROPERTIES = [
    ("Franklin Distribution Center", "Franklin, Kentucky", 833_000),
    ("Macon Distribution Center", "Macon, Georgia", 684_000),
]

# ---------------------------------------------------------------------------
# Helper – create schema and populate
# ---------------------------------------------------------------------------

def create_schema(con: sqlite3.Connection):
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS properties (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            location TEXT NOT NULL,
            square_footage INTEGER NOT NULL,
            accounting_classification TEXT NOT NULL  -- 'SG&A' or 'Cost of Sales'
        );
        """
    )
    con.commit()


def populate(con: sqlite3.Connection):
    con.executemany(
        "INSERT INTO properties (name, location, square_footage, accounting_classification) VALUES (?, ?, ?, 'SG&A');",
        SGA_PROPERTIES,
    )
    con.executemany(
        "INSERT INTO properties (name, location, square_footage, accounting_classification) VALUES (?, ?, ?, 'Cost of Sales');",
        COST_OF_SALES_PROPERTIES,
    )
    con.commit()


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for SG&A question")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Remove existing file to ensure idempotency
    if db_path.exists():
        db_path.unlink()

    with sqlite3.connect(db_path) as con:
        create_schema(con)
        populate(con)

    print(f"Synthetic database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
