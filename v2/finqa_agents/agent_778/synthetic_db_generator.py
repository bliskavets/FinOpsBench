import argparse
import sqlite3
from pathlib import Path

"""Synthetic database generator for the finance guarantees scenario.
It builds the minimal set of tables and rows required to compute the
answer for the question: "what is the total amount guaranteed by the
parent company in 2016?".  

Schema
------
parent_company_guarantees
    id          INTEGER PRIMARY KEY
    year        INTEGER            -- calendar year of the data point
    category    TEXT               -- type of guarantee (e.g., lease, credit)
    amount_mm   REAL               -- amount in millions USD
"""


def build_db(db_path: Path) -> None:
    # Connect (will create if it does not exist)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS parent_company_guarantees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            amount_mm REAL NOT NULL
        );
        """
    )

    # Purge any existing demo data (to make the generator idempotent)
    cur.execute("DELETE FROM parent_company_guarantees;")

    # Insert the minimal required data rows.
    rows = [
        (2016, "lease_obligations", 857.3),
        (2016, "credit_facilities", 395.6),
        # A couple of extra rows for context (not required for the calculation)
        (2015, "lease_obligations", 619.4),
        (2015, "credit_facilities", 336.5),
    ]

    cur.executemany(
        "INSERT INTO parent_company_guarantees (year, category, amount_mm) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    build_db(db_path)


if __name__ == "__main__":
    main()
