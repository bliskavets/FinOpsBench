import argparse
import sqlite3
import os

"""
This script builds a minimal SQLite database that contains exactly the
information required to answer the question:
"What was the ratio of the mortgage servicing rights (MSRS) for 2008 compared
 to 2007 on Citigroup’s consolidated balance sheet?"

The database produced here purposefully stores just the MSRS balances for the
years 2008 and 2007. More complexity will be introduced in the augmented
version generated later in the pipeline.
"""

def build_db(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Drop table if it already exists (idempotency when re-running the script)
    cur.execute("DROP TABLE IF EXISTS msrs_balance_sheet")

    # Create schema
    cur.execute(
        """
        CREATE TABLE msrs_balance_sheet (
            year INTEGER PRIMARY KEY,
            amount_billion REAL -- amount of MSRS reported on balance sheet, in billions of dollars
        )
        """
    )

    # Insert the two required rows
    data = [
        (2008, 5.7),  # December 31 2008 balance
        (2007, 8.4),  # December 31 2007 balance
    ]
    cur.executemany("INSERT INTO msrs_balance_sheet (year, amount_billion) VALUES (?, ?)", data)

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for MSRS question.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    with sqlite3.connect(args.output) as conn:
        build_db(conn)


if __name__ == "__main__":
    main()