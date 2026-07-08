import argparse
import sqlite3
import os
from datetime import date

"""
Synthetic Database Generator (Step 2)
------------------------------------
This script builds a minimal SQLite database that contains the information
needed to answer the question:

    "What portion of the IPO net proceeds was used for redemptions of class B
     and class C (series I) common stock on March 2008?"

Schema
------
Only a single table is required for the basic version of the environment:

1. transactions
   • id              INTEGER PRIMARY KEY
   • category        TEXT        -- short machine‐friendly tag
   • description     TEXT        -- human readable description
   • amount_billion  REAL        -- signed amount expressed in billions USD
   • event_date      TEXT        -- ISO‐8601 date string (YYYY-MM-DD)

Two rows are inserted:
   a) The total net IPO proceeds (positive inflow)
   b) The March-2008 redemption of class B & class C (series I) shares

Both rows are all that is needed to compute the requested percentage.
"""

def build_db(db_path: str):
    # Remove existing DB to start fresh (helpful for repeated runs)
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the single required table.
    cur.execute(
        """
        CREATE TABLE transactions (
            id INTEGER PRIMARY KEY,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            amount_billion REAL NOT NULL,
            event_date TEXT NOT NULL
        )
        """
    )

    # Insert the two critical rows.
    transactions = [
        (
            1,
            "net_ipo_proceeds",
            "Net IPO proceeds from March 2008 IPO",
            19.1,  # +19.1 billion USD
            "2008-03-19",
        ),
        (
            2,
            "redemption_class_b_c_series_i",
            "March 2008 redemptions of class B and class C (series I) common stock",
            -13.4,  # −13.4 billion USD cash outflow
            "2008-03-20",
        ),
    ]

    cur.executemany(
        "INSERT INTO transactions (id, category, description, amount_billion, event_date) VALUES (?, ?, ?, ?, ?)",
        transactions,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
