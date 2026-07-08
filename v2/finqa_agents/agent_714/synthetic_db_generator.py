import argparse
import sqlite3
import os

"""
Synthetic Database Generator (initial version)
---------------------------------------------
This script builds a very small SQLite database that contains just enough
information to compute the percentual change in cash & cash equivalents for the
financial reporting year 2004, which is the question we will ultimately answer.

Schema
======
Table: cash_flow_summary
    id            INTEGER PRIMARY KEY AUTOINCREMENT
    year          INTEGER  -- fiscal year the metric relates to
    metric        TEXT     -- name of the metric
    amount        REAL     -- numeric amount in thousands USD (same as source)

Only the beginning-of-period and end-of-period cash balances for 2004 are
inserted, because those two values are sufficient to derive the percentual
change.
"""

def build_database(db_path: str):
    # Ensure the directory exists
    os.makedirs(os.path.dirname(db_path) or '.', exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cash_flow_summary (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            year   INTEGER NOT NULL,
            metric TEXT    NOT NULL,
            amount REAL    NOT NULL
        );
        """
    )

    # Remove any rows that might already exist for a clean build
    cur.execute("DELETE FROM cash_flow_summary WHERE year = 2004;")

    # Insert the required rows for 2004
    rows = [
        (2004, 'cash_and_cash_equivalents_beginning', 34968.0),
        (2004, 'cash_and_cash_equivalents_end',       30475.0),
    ]
    cur.executemany(
        "INSERT INTO cash_flow_summary (year, metric, amount) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()