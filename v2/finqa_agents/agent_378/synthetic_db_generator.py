import argparse
import sqlite3
import os

"""
This script generates a minimal synthetic SQLite database that
contains just enough information to answer the question:
    "What is the difference in effective borrowing rate in 2015 due to the use of swaps?"

The relevant values come from Morgan Stanley's disclosure for 2015:
    • Weighted-average coupon of long-term borrowings at period-end   → 4.0  (percent)
    • Effective average borrowing rate for long-term borrowings *after swaps* → 2.1 (percent)

The difference (coupon – effective) is therefore 1.9 percentage points.

Database schema (very small for the initial version):
    borrowing_rates(
        year    INTEGER,
        metric  TEXT,          -- e.g. 'coupon', 'effective_after_swaps'
        value   REAL,          -- numeric percentage, e.g. 4.0 means 4.0%
        PRIMARY KEY(year, metric)
    )

We also load extra rows for 2014 and 2013 so that the table looks realistic
and is not trivially single-row.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS borrowing_rates (
            year   INTEGER NOT NULL,
            metric TEXT    NOT NULL,
            value  REAL    NOT NULL,
            PRIMARY KEY (year, metric)
        );
        """
    )
    conn.commit()


def insert_baseline_data(conn: sqlite3.Connection):
    data = [
        # year,     metric,                     value
        (2015, 'coupon',                     4.0),
        (2015, 'effective_after_swaps',      2.1),
        (2014, 'coupon',                     4.2),
        (2014, 'effective_after_swaps',      2.3),
        (2013, 'coupon',                     4.4),
        (2013, 'effective_after_swaps',      2.2),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO borrowing_rates(year, metric, value) VALUES (?,?,?);",
        data,
    )
    conn.commit()


def main(db_path: str):
    # Remove existing DB if present to ensure idempotency during repeated runs
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        insert_baseline_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()
    main(args.output)
