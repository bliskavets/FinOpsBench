import argparse
import os
import sqlite3

"""
Synthetic Database Generator for the AES acquisition disclosure scenario.

This script builds a small SQLite database that models the preliminary
purchase-price allocation schedule that appears in the scenario.  The database
is intentionally minimal for the **base** environment – it contains exactly the
information required to calculate the total amount of *current assets* that
were acquired.

Schema (v1):
    asset_items
        id                  INTEGER PRIMARY KEY
        name                TEXT        -- e.g. "cash", "accounts receivable"
        amount_millions     INTEGER     -- numeric amount already in millions
        classification      TEXT        -- "current_asset", "noncurrent_asset",
                                         -- "liability", "equity", "summary"

Only one table is required at this stage; additional complexity will be added
in the augmented version.
"""

RAW_TABLE = [
    ("cash", 116, "current_asset"),
    ("accounts receivable", 278, "current_asset"),
    ("inventory", 124, "current_asset"),
    ("other current assets", 41, "current_asset"),
    ("property plant and equipment", 2549, "noncurrent_asset"),
    ("intangible assets subject to amortization", 166, "noncurrent_asset"),
    ("intangible assets 2014indefinite-lived", 5, "noncurrent_asset"),
    ("regulatory assets", 201, "noncurrent_asset"),
    ("other noncurrent assets", 58, "noncurrent_asset"),
    ("current liabilities", -401, "liability"),
    ("non-recourse debt", -1255, "liability"),
    ("deferred taxes", -558, "liability"),
    ("regulatory liabilities", -117, "liability"),
    ("other noncurrent liabilities", -195, "liability"),
    ("redeemable preferred stock", -18, "equity"),
    ("net identifiable assets acquired", 994, "summary"),
    ("goodwill", 2489, "summary"),
    ("net assets acquired", 3483, "summary"),
]

def build_database(db_path: str):
    # Remove existing DB if any to start fresh (idempotent for generator calls).
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE asset_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            amount_millions INTEGER NOT NULL,
            classification TEXT NOT NULL
        );
        """
    )

    # Populate rows
    cur.executemany(
        "INSERT INTO asset_items (name, amount_millions, classification) VALUES (?,?,?);",
        RAW_TABLE,
    )

    # Commit & close
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate synthetic finance SQLite database for the AES acquisition scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic database successfully created at {args.output}")


if __name__ == "__main__":
    main()
