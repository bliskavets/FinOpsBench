import argparse
import sqlite3
import os

# -----------------------------------------------------------------------------
# synthetic_db_generator.py
# -----------------------------------------------------------------------------
# This script creates a lightweight SQLite database that contains just enough
# information to allow a program (or an agent through abstracted tools) to
# compute the percentage change in rent expense that is included in Selling,
# General & Administrative (SG&A) expense from 2014 to 2015.
#
# Schema (minimal version):
#     rent_expense(
#         year                INTEGER PRIMARY KEY,
#         amount_million      REAL    -- stored in millions of USD
#     )
# -----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS rent_expense (
            year            INTEGER PRIMARY KEY,
            amount_million  REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the rent expense amounts (in millions of USD)."""
    data = [
        (2013, 41.8),
        (2014, 59.0),
        (2015, 83.0),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO rent_expense(year, amount_million) VALUES (?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite DB will be stored",
    )
    args = parser.parse_args()

    # Remove existing DB at the path (if any) to ensure idempotency.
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
