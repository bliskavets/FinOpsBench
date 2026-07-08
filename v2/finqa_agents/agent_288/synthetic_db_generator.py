import argparse
import sqlite3
import os

"""
This script builds a *minimal* SQLite database that contains
the information required to answer the sample question:
"What portion of the total purchase consideration was issued at the time of the true-up?"

Schema (very small on purpose):
-------------------------------------------------------------
TABLE purchase_consideration_items
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    item_name         TEXT UNIQUE NOT NULL,
    amount_millions   REAL NOT NULL           -- stored in millions USD
-------------------------------------------------------------

The script fills the table with synthetic data mirroring the key numbers
that appear in the scenario description.
"""

def build_database(db_path: str):
    # Remove existing DB if any for idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Create schema
    cur.execute(
        """
        CREATE TABLE purchase_consideration_items (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name       TEXT UNIQUE NOT NULL,
            amount_millions REAL NOT NULL
        );
        """
    )

    # 2. Populate with the necessary rows (values expressed in millions USD)
    rows = [
        ("Visa Inc. common stock", 16785),
        ("Visa Europe put option", 346),
        ("Liability under framework agreement", 132),
        ("Total purchase consideration issued at reorganization date", 17263),
        (
            "Visa Inc. shares issued as additional purchase consideration at the time of the true-up",
            1150,
        ),
        ("Total purchase consideration", 18413),
    ]
    cur.executemany(
        "INSERT INTO purchase_consideration_items (item_name, amount_millions) VALUES (?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic_finance.db for the Visa question scenario")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output SQLite database")
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic database successfully generated at {args.output}")


if __name__ == "__main__":
    main()
