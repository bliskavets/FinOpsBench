import argparse
import sqlite3
import os
import random

"""
Synthetic database generator for the financial-notes scenario.
The database only needs to contain the minimal information required to answer
"What is the yearly amortization expense related to customer-related intangible
assets (in thousands)?" – yet it should look realistic.

Schema
------
1. purchase_price_allocation
   id                INTEGER PRIMARY KEY
   asset_type        TEXT            -- e.g. "goodwill", "customer-related intangible assets"
   amount_thousands  REAL            -- amount expressed in thousands of USD

2. amortization_info
   id                INTEGER PRIMARY KEY
   asset_type        TEXT
   amortization_years INTEGER        -- useful life in years

Only one row from each table is strictly necessary for the answer, but we add
some extra distractor rows so that an agent cannot simply `SELECT * LIMIT 1`.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS purchase_price_allocation (
            id INTEGER PRIMARY KEY,
            asset_type TEXT NOT NULL,
            amount_thousands REAL NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS amortization_info (
            id INTEGER PRIMARY KEY,
            asset_type TEXT NOT NULL,
            amortization_years INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # --- purchase_price_allocation ---
    assets = [
        ("goodwill", 6286),
        ("customer-related intangible assets", 3248),
        ("contract-based intangible assets", 952),
        ("trademark", 224),
        ("property and equipment", 300),
    ]
    # Insert distractor extra assets
    extra_assets = [
        ("software", 1500),
        ("leasehold improvements", 870),
        ("brand value", 1100),
    ]
    assets.extend(extra_assets)

    cur.executemany(
        "INSERT INTO purchase_price_allocation (asset_type, amount_thousands) VALUES (?, ?);",
        assets,
    )

    # --- amortization_info ---
    amort_info = [
        ("customer-related intangible assets", 11),
        ("contract-based intangible assets", 7),
        ("trademark", 5),
        ("software", 3),
        ("leasehold improvements", 8),
    ]
    # also goodwill (non-amortizable) – indicated by 0 years
    amort_info.append(("goodwill", 0))

    cur.executemany(
        "INSERT INTO amortization_info (asset_type, amortization_years) VALUES (?, ?);",
        amort_info,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output SQLite DB file")
    args = parser.parse_args()

    # Remove existing db if present to start fresh
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()