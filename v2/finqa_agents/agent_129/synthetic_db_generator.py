import argparse
import sqlite3
from datetime import datetime

"""
Synthetic Database Generator (initial version)
---------------------------------------------
This script creates a *very small* SQLite database that
contains the minimum amount of information required to
answer the sample question:

    "How is the cash-flow statement from financing activities affected by the
     sales of common stock during the 4th quarter of 2013?"

In accounting terms, the cash-flow impact equals the cash proceeds received
from the sales.  The proceeds can be calculated as

        total_shares_sold * weighted_average_price_per_share

Consequently, the database only needs to record, for each sale period, the
number of shares sold and the (average) selling price.

Table: equity_sales
-------------------
Columns
    id              INTEGER PRIMARY KEY
    period_start    TEXT   -- ISO date (YYYY-MM-DD)
    period_end      TEXT   -- ISO date (YYYY-MM-DD)
    shares_sold     INTEGER
    average_price   REAL   -- USD per share

The *real* numeric data necessary for the answer is the last row below
(5,000 shares @ 106.32 USD).
The first two rows intentionally contain nonsense price data so that an
agent must still reason about which data are usable.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS equity_sales (
            id INTEGER PRIMARY KEY,
            period_start TEXT,
            period_end   TEXT,
            shares_sold  INTEGER,
            average_price REAL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Rows mimicking the disclosure table in the annual report.
    sales_rows = [
        # Two placeholder rows – price values here are garbage on purpose.
        ("2013-09-29", "2013-10-26", 2013, 2013.0),
        ("2013-10-27", "2013-11-23", 2013, 2013.0),
        # The only *valid* numeric row for Q4-2013 sales.
        ("2013-11-24", "2013-12-28", 5000, 106.32),
    ]

    cur.executemany(
        """
        INSERT INTO equity_sales (period_start, period_end, shares_sold, average_price)
        VALUES (?,?,?,?);
        """,
        sales_rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
