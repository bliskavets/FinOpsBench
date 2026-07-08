import argparse
import sqlite3
from datetime import date

"""
Synthetic DB Generator (base version)
------------------------------------
This script builds a minimal SQLite database that contains just enough
information to compute the growth rate in share price between:
  1. The highest price during the quarter ended December 31, 2006
  2. The closing price on February 22, 2007

Two tables are created:
1. quarter_prices
   Columns:
       id               INTEGER PRIMARY KEY
       year             INTEGER        -- e.g., 2006
       quarter_label    TEXT           -- e.g., 'Q4'
       quarter_end_date DATE           -- ISO date string of the final day of the quarter
       high_price       REAL           -- Highest share price in that quarter
       low_price        REAL           -- Lowest share price (included for realism)

2. daily_closing_prices
   Columns:
       id      INTEGER PRIMARY KEY
       as_of   DATE    -- Trade date of the closing price
       close   REAL    -- Closing share price

Only the few records required to answer the question are inserted, but the
schema leaves space for future augmentation.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Drop the tables if they already exist (idempotent generation)
    cur.execute("DROP TABLE IF EXISTS quarter_prices;")
    cur.execute("DROP TABLE IF EXISTS daily_closing_prices;")

    # Create quarter_prices table
    cur.execute(
        """
        CREATE TABLE quarter_prices (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            year             INTEGER NOT NULL,
            quarter_label    TEXT    NOT NULL,
            quarter_end_date DATE    NOT NULL,
            high_price       REAL    NOT NULL,
            low_price        REAL    NOT NULL
        );
        """
    )

    # Create daily_closing_prices table
    cur.execute(
        """
        CREATE TABLE daily_closing_prices (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            as_of  DATE NOT NULL,
            close  REAL NOT NULL
        );
        """
    )

    conn.commit()


def populate_seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert the four 2006 quarterly highs/lows (only Q4 is strictly required but others add realism)
    quarter_records = [
        (2006, "Q1", date(2006, 3, 31).isoformat(), 32.68, 26.66),
        (2006, "Q2", date(2006, 6, 30).isoformat(), 35.75, 27.35),
        (2006, "Q3", date(2006, 9, 30).isoformat(), 36.92, 29.98),
        (2006, "Q4", date(2006, 12, 31).isoformat(), 38.74, 35.21),
    ]
    cur.executemany(
        """
        INSERT INTO quarter_prices (year, quarter_label, quarter_end_date, high_price, low_price)
        VALUES (?, ?, ?, ?, ?);
        """,
        quarter_records,
    )

    # Insert one daily closing price (Feb 22, 2007)
    daily_records = [
        (date(2007, 2, 22).isoformat(), 40.38),
    ]
    cur.executemany(
        """
        INSERT INTO daily_closing_prices (as_of, close)
        VALUES (?, ?);
        """,
        daily_records,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for share-price question.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
