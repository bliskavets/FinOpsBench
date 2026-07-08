import argparse
import sqlite3
from pathlib import Path

"""Synthetic database generator for the basic environment (step 2).
Creates the minimal schema required to compute the percent change in the
amount kept as collateral between 2008 and 2009.

Schema
======
collateral_amounts
------------------
    year                INTEGER  (unique)
    amount_billion      REAL     (collateral held, in billions of USD)
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Drop the table if it already exists to make reruns idempotent
    cur.execute("DROP TABLE IF EXISTS collateral_amounts")

    # Create the table
    cur.execute(
        """
        CREATE TABLE collateral_amounts (
            year INTEGER PRIMARY KEY,
            amount_billion REAL NOT NULL
        )
        """
    )
    conn.commit()


def insert_seed_data(conn: sqlite3.Connection):
    """Insert the minimal seed data necessary to answer the question."""
    data = [
        (2008, 333.07),  # 2008 collateral in billions of USD
        (2009, 375.92),  # 2009 collateral in billions of USD
    ]

    conn.executemany(
        "INSERT INTO collateral_amounts (year, amount_billion) VALUES (?, ?)", data
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB with collateral amounts for 2008 & 2009.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be written.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        insert_seed_data(conn)
    finally:
        conn.close()

    print(f"Synthetic database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
