import argparse
import sqlite3
from pathlib import Path

"""
Synthetic DB Generator for PayPros acquisition scenario (minimal version).
Creates a SQLite database with the minimal schema and data necessary to
compute what percentage of assets acquired in the PayPros acquisition are
deductible for tax purposes.

Schema:
1. acquisitions
   - id INTEGER PRIMARY KEY
   - name TEXT NOT NULL
   - acquisition_date TEXT

2. asset_categories
   - id INTEGER PRIMARY KEY
   - name TEXT NOT NULL UNIQUE

3. acquisition_asset_allocations
   - id INTEGER PRIMARY KEY
   - acquisition_id INTEGER NOT NULL REFERENCES acquisitions(id),
   - asset_category_id INTEGER NOT NULL REFERENCES asset_categories(id),
   - amount_thousands REAL NOT NULL,
   - deductible_for_tax INTEGER NOT NULL CHECK (deductible_for_tax in (0,1))
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS acquisitions (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            acquisition_date TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS asset_categories (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS acquisition_asset_allocations (
            id INTEGER PRIMARY KEY,
            acquisition_id INTEGER NOT NULL,
            asset_category_id INTEGER NOT NULL,
            amount_thousands REAL NOT NULL,
            deductible_for_tax INTEGER NOT NULL CHECK (deductible_for_tax in (0,1)),
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id),
            FOREIGN KEY (asset_category_id) REFERENCES asset_categories(id)
        );
        """
    )

    conn.commit()


def seed_paypros_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert acquisition
    cur.execute(
        "INSERT INTO acquisitions (name, acquisition_date) VALUES (?, ?);",
        ("PayPros", "2014-03-04"),
    )
    paypros_id = cur.lastrowid

    # Define asset categories and whether each is deductible for tax purposes
    asset_info = [
        ("goodwill", 271_577, 0),  # not deductible
        ("customer-related intangible assets", 147_500, 1),  # deductible (amortizable)
        ("contract-based intangible assets", 31_000, 1),  # deductible (amortizable)
        ("acquired technology", 10_700, 1),  # deductible (amortizable)
        ("fixed assets", 1_680, 0),  # treat as non-deductible for this simplified model
        ("other assets", 4_230, 0),  # non-deductible / not relevant
    ]

    for name, amount, deductible in asset_info:
        # Ensure asset category exists (unique constraint avoids duplicates)
        cur.execute(
            "INSERT OR IGNORE INTO asset_categories (name) VALUES (?);", (name,)
        )
        cur.execute(
            "SELECT id FROM asset_categories WHERE name = ?;", (name,)
        )
        (category_id,) = cur.fetchone()

        # Insert allocation row
        cur.execute(
            """
            INSERT INTO acquisition_asset_allocations (
                acquisition_id, asset_category_id, amount_thousands, deductible_for_tax
            ) VALUES (?, ?, ?, ?);
            """,
            (paypros_id, category_id, amount, deductible),
        )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for PayPros acquisition scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite DB file to create.")
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # remove existing DB to ensure clean seed

    conn = sqlite3.connect(db_path)

    try:
        create_schema(conn)
        seed_paypros_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
