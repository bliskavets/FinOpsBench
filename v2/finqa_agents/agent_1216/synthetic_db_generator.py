import argparse
import os
import sqlite3

"""
synthetic_db_generator.py
------------------------
This script builds a minimal SQLite database that contains the information
required to answer the question:
    "What is the percentage change in the balance of unrecognized tax benefits during 2007?"

We model the reconciliation schedule as a simple table that stores each line
item (e.g., opening balance, closing balance, increases, decreases) for a
specific fiscal year.

Only the fields strictly necessary to compute the answer are inserted, but we
also add a few extra rows (different years / labels) so that the future agent
receives a non-trivial dataset to query against.
"""

def build_database(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Drop if the table already exists to ensure idempotency
    cur.execute("DROP TABLE IF EXISTS tax_unrecognized_reconciliation")

    # Create the schema
    cur.execute(
        """
        CREATE TABLE tax_unrecognized_reconciliation (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,
            label TEXT NOT NULL,
            amount REAL NOT NULL
        );
        """
    )

    # Insert the reconciliation data for 2007 (REQUIRED rows)
    reconciliation_2007 = [
        (2007, "balance as of january 1", 193.0),
        (2007, "increases in tax positions for the current year", 2.0),
        (2007, "increases in tax positions for prior years", 28.0),
        (2007, "decreases in tax positions of prior years", -21.0),
        (2007, "settlements", -2.0),
        (2007, "balance as of december 31", 200.0),
    ]

    # A handful of IRRELEVANT rows (noise) for 2006 & 2008 to avoid trivial extraction
    reconciliation_noise = [
        (2006, "balance as of january 1", 170.0),
        (2006, "balance as of december 31", 193.0),
        (2008, "balance as of january 1", 200.0),
        (2008, "balance as of december 31", 215.0),
    ]

    cur.executemany(
        "INSERT INTO tax_unrecognized_reconciliation (fiscal_year, label, amount) VALUES (?, ?, ?);",
        reconciliation_2007 + reconciliation_noise,
    )

    conn.commit()


def main(output_path: str):
    # Remove the file if it already exists for a clean rebuild
    if os.path.exists(output_path):
        os.remove(output_path)

    conn = sqlite3.connect(output_path)
    try:
        build_database(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance sqlite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    main(args.output)