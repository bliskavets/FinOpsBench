import argparse
import os
import sqlite3
from datetime import datetime, timedelta

"""
Synthetic database generator for the initial (non-augmented) environment.
It creates only the minimal schema that is required to answer the question:
"What was the market cap of common stock as of March 28, 2005?"

The correct logic needs two factual pieces of information:
1. The last reported closing price of the common stock on 2005-03-28.
2. The number of holders of record on the same date.

To promote a two-hop reasoning chain we deliberately store those two
numbers in two different tables so that an agent will have to combine
them to derive the final answer.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _iso(date_str: str) -> str:
    """Convert a pretty date such as 'March 28, 2005' to ISO '2005-03-28'."""
    return datetime.strptime(date_str, "%B %d, %Y").strftime("%Y-%m-%d")


def create_schema(con: sqlite3.Connection):
    cur = con.cursor()

    # Table 1: market prices (daily close)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS daily_prices (
            trade_date TEXT PRIMARY KEY,
            closing_price REAL NOT NULL
        );
        """
    )

    # Table 2: holders of record (captured infrequently)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS daily_holders (
            record_date TEXT PRIMARY KEY,
            holders_of_record INTEGER NOT NULL
        );
        """
    )

    con.commit()


def populate_data(con: sqlite3.Connection):
    cur = con.cursor()

    # Key date required for the answer
    target_iso = _iso("March 28, 2005")

    # Insert the ground-truth rows
    cur.execute(
        "INSERT OR REPLACE INTO daily_prices (trade_date, closing_price) VALUES (?, ?);",
        (target_iso, 10.26),
    )
    cur.execute(
        "INSERT OR REPLACE INTO daily_holders (record_date, holders_of_record) VALUES (?, ?);",
        (target_iso, 188),
    )

    # Add a handful of distractor rows around the same period
    base_date = datetime.strptime(target_iso, "%Y-%m-%d")
    for offset, px, h in [(-2, 10.14, 189), (-1, 10.00, 190), (1, 10.50, 187), (2, 10.40, 186)]:
        d = (base_date + timedelta(days=offset)).strftime("%Y-%m-%d")
        cur.execute(
            "INSERT OR IGNORE INTO daily_prices (trade_date, closing_price) VALUES (?, ?);",
            (d, px),
        )
        cur.execute(
            "INSERT OR IGNORE INTO daily_holders (record_date, holders_of_record) VALUES (?, ?);",
            (d, h),
        )

    con.commit()


# ---------------------------------------------------------------------------
# Main script entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be created",
    )
    args = parser.parse_args()

    # Remove an existing DB if present to ensure deterministic builds
    if os.path.exists(args.output):
        os.remove(args.output)

    con = sqlite3.connect(args.output)

    try:
        create_schema(con)
        populate_data(con)
    finally:
        con.close()


if __name__ == "__main__":
    main()