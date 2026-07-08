import argparse
import sqlite3
import os

"""
This script generates a very small SQLite database that includes just the data
required to answer the question:
    "the deepwater write-down was what percent of total impairments?"

Schema (kept intentionally minimal for the initial, non-augmented version):
    impairments (
        id                INTEGER PRIMARY KEY AUTOINCREMENT,
        asset_name        TEXT NOT NULL,
        impairment_amount REAL NOT NULL,   -- stored in millions of USD
        fiscal_year       INTEGER NOT NULL
    )

Rows (all for fiscal_year = 2010):
    Southland (Huntington Beach)   | 200
    Tisza II                       |  85
    Deepwater                      |  79
    Other                          |  25

The database is written to the file supplied via --output (default
"synthetic_finance.db").
"""

def generate_db(db_path: str):
    # Ensure the folder exists
    os.makedirs(os.path.dirname(db_path) or '.', exist_ok=True)

    # Connect to (and create) the SQLite DB
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # Create the single table needed for the basic environment
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS impairments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                asset_name TEXT NOT NULL,
                impairment_amount REAL NOT NULL,
                fiscal_year INTEGER NOT NULL
            );
            """
        )

        # Clear any existing rows to keep script idempotent
        cur.execute("DELETE FROM impairments;")

        # Insert the four impairment records for 2010
        impairment_rows = [
            ("Southland (Huntington Beach)", 200.0, 2010),
            ("Tisza II",                         85.0, 2010),
            ("Deepwater",                       79.0, 2010),
            ("Other",                           25.0, 2010)
        ]
        cur.executemany(
            "INSERT INTO impairments (asset_name, impairment_amount, fiscal_year) VALUES (?,?,?);",
            impairment_rows,
        )
        conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to generate",
    )
    args = parser.parse_args()

    generate_db(args.output)


if __name__ == "__main__":
    main()
