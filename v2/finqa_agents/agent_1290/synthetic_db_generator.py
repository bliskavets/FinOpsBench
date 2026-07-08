import argparse
import os
import sqlite3

"""Synthetic database generator for the initial (non-augmented) environment.
This script builds the minimal schema needed to compute the requested metric:
percentage of total debt maturities that amortize after 2011.
The database consists of two tables:

1. debt_maturities  – individual maturity buckets with their outstanding
   principal balances (in thousands of US dollars).
   Columns:
       year_bucket TEXT  – label for the maturity bucket (e.g. "2007", "thereafter").
       amount_thousands INTEGER – principal balance for that bucket.

2. debt_totals – single-row style table keeping high-level aggregates that are
   referenced elsewhere in the filing.
   Columns:
       metric TEXT PRIMARY KEY – name of the metric (e.g. "total_maturities").
       amount_thousands INTEGER – corresponding value.
"""

def build_database(db_path: str):
    # Remove an existing file to start clean, makes reruns idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE debt_maturities (
            year_bucket TEXT PRIMARY KEY,
            amount_thousands INTEGER NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE debt_totals (
            metric TEXT PRIMARY KEY,
            amount_thousands INTEGER NOT NULL
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate debt_maturities with the schedule disclosed in the filing
    # ------------------------------------------------------------------
    maturities_data = [
        ("2007", 130_206),
        ("2008", 33_117),
        ("2009", 372_725),
        ("2010", 265_915),
        ("2011", 273_761),
        ("thereafter", 1_261_265),
    ]
    cur.executemany("INSERT INTO debt_maturities VALUES (?, ?);", maturities_data)

    # ------------------------------------------------------------------
    # Populate debt_totals with the aggregate balance
    # ------------------------------------------------------------------
    cur.execute(
        "INSERT INTO debt_totals VALUES (?, ?);",
        ("total_maturities", 2_336_989),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be generated",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
