import argparse
import sqlite3
from datetime import datetime

"""
This script generates a very small SQLite database that is just rich enough to
answer the ROI-style question from the scenario:
    "what is the roi of an investment in s&p500 in 2004 and sold in 2006?"

Schema
------
1. indices
   id          INTEGER PRIMARY KEY
   name        TEXT UNIQUE            -- e.g. "s&p 500 index"

2. index_prices
   id          INTEGER PRIMARY KEY
   index_id    INTEGER NOT NULL REFERENCES indices(id)
   price_date  TEXT    NOT NULL       -- ISO date string YYYY-MM-DD
   price       REAL    NOT NULL       -- closing price at that date (the $100 rebased values)
   UNIQUE(index_id, price_date)

The contents are limited to the three rows that appear in the original table
for dates 2004-12-31 through 2006-12-31 so that the correct answer can be
computed by looking up the two price points and applying the ROI formula.
"""

def seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert indices
    indices = [
        (1, "united parcel service inc."),
        (2, "s&p 500 index"),
        (3, "dow jones transportation average"),
    ]
    cur.executemany("INSERT INTO indices(id, name) VALUES (?, ?)", indices)

    # Helper to convert mm/dd/yy style date to ISO YYYY-MM-DD
    def convert(d: str) -> str:
        return datetime.strptime(d, "%m/%d/%y").strftime("%Y-%m-%d")

    # Prices are the rebased $100 cumulative return figures shown in the table
    prices = [
        # UPS
        (1, convert("12/31/04"), 100.00),
        (1, convert("12/31/05"), 89.49),
        (1, convert("12/31/06"), 91.06),
        # S&P 500
        (2, convert("12/31/04"), 100.00),
        (2, convert("12/31/05"), 104.91),
        (2, convert("12/31/06"), 121.48),
        # Dow Jones Transport
        (3, convert("12/31/04"), 100.00),
        (3, convert("12/31/05"), 111.65),
        (3, convert("12/31/06"), 122.61),
    ]
    cur.executemany(
        "INSERT INTO index_prices(index_id, price_date, price) VALUES (?, ?, ?)",
        prices,
    )

    conn.commit()


def create_db(output_path: str):
    conn = sqlite3.connect(output_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS indices (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS index_prices (
            id         INTEGER PRIMARY KEY,
            index_id   INTEGER NOT NULL,
            price_date TEXT    NOT NULL,
            price      REAL    NOT NULL,
            UNIQUE(index_id, price_date),
            FOREIGN KEY(index_id) REFERENCES indices(id)
        );
        """
    )

    seed_data(conn)
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Output path for the generated SQLite database",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()