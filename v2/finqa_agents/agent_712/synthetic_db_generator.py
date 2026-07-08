import argparse
import sqlite3
from datetime import datetime

"""
This script generates a very small synthetic SQLite database that
contains exactly the information required to answer the sample
financial question:

    "what is the maximum variance during the quarter ended in
     september 31 , 2005?"

The variance is defined here as (high price – low price) within a
single quarter.  Therefore, the only data we really need are the high
and low intraday prices for the relevant quarters.

The database schema is intentionally minimal at this stage (step 2):

Table: stock_price_ranges
    id               INTEGER PRIMARY KEY AUTOINCREMENT
    quarter_label    TEXT               -- e.g. "quarter endedseptember 30 2005"
    quarter_end_date TEXT               -- ISO‐formatted date string, e.g. "2005-09-30"
    high_price       REAL               -- intraday high share price for the quarter
    low_price        REAL               -- intraday low share price for the quarter

In later steps (augmented version) we will expand the schema and add
more distracting data, but for now the goal is simply to recreate a
faithful synthetic representation of the relevant table excerpt.
"""

def seed_initial_data(cur):
    """Insert the four 2005 quarterly rows from the scenario."""

    data = [
        (
            "quarterended march 312005",  # original quirky label
            "2005-03-31",
            18.65,
            15.10,
        ),
        (
            "quarter endedjune 302005",
            "2005-06-30",
            18.16,
            13.54,
        ),
        (
            "quarter endedseptember 30 2005",
            "2005-09-30",
            20.06,
            15.88,
        ),
        (
            "quarter endeddecember 312005",
            "2005-12-31",
            19.76,
            15.58,
        ),
    ]

    cur.executemany(
        """
        INSERT INTO stock_price_ranges (
            quarter_label,
            quarter_end_date,
            high_price,
            low_price
        ) VALUES (?,?,?,?)
        """,
        data,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the generated SQLite DB will be stored.",
    )
    args = parser.parse_args()

    # Create (or overwrite) the SQLite database.
    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    # Ensure clean slate.
    cur.execute("DROP TABLE IF EXISTS stock_price_ranges")

    # Create the single required table.
    cur.execute(
        """
        CREATE TABLE stock_price_ranges (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            quarter_label TEXT NOT NULL,
            quarter_end_date TEXT NOT NULL,
            high_price REAL NOT NULL,
            low_price REAL NOT NULL
        )
        """
    )

    # Populate with the synthetic data.
    seed_initial_data(cur)

    # Commit and close.
    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()
