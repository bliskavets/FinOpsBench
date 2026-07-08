import argparse
import sqlite3
import os
from datetime import datetime

"""
synthetic_db_generator.py
-------------------------
Creates a minimal SQLite database that contains the information required to
answer the question:
    "How much of the Softer assets acquired were hard assets?"

Schema (minimal version – will be augmented later):

1. acquisitions
   id                INTEGER PRIMARY KEY
   company_name      TEXT            -- e.g. "So.f.ter S.p.A."
   acquisition_date  TEXT ISO8601    -- e.g. "2016-12-01"

2. asset_breakdown
   id                INTEGER PRIMARY KEY
   acquisition_id    INTEGER REFERENCES acquisitions(id)
   asset_category    TEXT            -- e.g. "property, plant & equipment, net"
   amount_mil_usd    REAL            -- amount in millions USD
   is_hard_asset     INTEGER         -- 1 = hard asset, 0 = not hard asset

The definition of a “hard asset” for this task is tangible long-lived assets
(PP&E). Therefore only the PP&E line is flagged as a hard asset (1).
All other asset categories are flagged as 0.
"""

def generate_database(db_path: str):
    # Remove existing DB if present (to allow re-runs without errors)
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create tables
    cur.execute(
        """
        CREATE TABLE acquisitions (
            id INTEGER PRIMARY KEY,
            company_name TEXT NOT NULL,
            acquisition_date TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE asset_breakdown (
            id INTEGER PRIMARY KEY,
            acquisition_id INTEGER NOT NULL,
            asset_category TEXT NOT NULL,
            amount_mil_usd REAL NOT NULL,
            is_hard_asset INTEGER NOT NULL CHECK(is_hard_asset IN (0,1)),
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id)
        );
        """
    )

    # Insert the Softer acquisition header
    cur.execute(
        "INSERT INTO acquisitions (company_name, acquisition_date) VALUES (?, ?);",
        ("So.f.ter S.p.A.", "2016-12-01")
    )
    acquisition_id = cur.lastrowid

    # Asset data (amounts in $ millions)
    asset_rows = [
        (acquisition_id, "cash and cash equivalents", 11, 0),
        (acquisition_id, "trade receivables – third party and affiliates", 53, 0),
        (acquisition_id, "inventories", 58, 0),
        (acquisition_id, "property, plant and equipment, net", 68, 1),  # Hard asset
        (acquisition_id, "intangible assets", 79, 0),
        (acquisition_id, "goodwill", 106, 0),
        (acquisition_id, "other assets", 33, 0),
    ]

    cur.executemany(
        """
        INSERT INTO asset_breakdown (acquisition_id, asset_category, amount_mil_usd, is_hard_asset)
        VALUES (?, ?, ?, ?);
        """,
        asset_rows
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for Softer acquisition.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved.")
    args = parser.parse_args()

    generate_database(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()