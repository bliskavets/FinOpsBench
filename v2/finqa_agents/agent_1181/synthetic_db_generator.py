import argparse
import sqlite3
import os

"""
This script creates a **minimal** SQLite database that contains exactly the
information required to answer the question:
    "what was the net three year change in the aoci balance for all derivatives and marketable securities?"

Strategy
--------
We store the year-end AOCI balances (already aggregated for all derivatives and
marketable securities) for the relevant years.  The answer is obtained by taking

    balance_2017 − balance_2014

Hence, only two records are strictly necessary, but we also create the 2015 and
2016 records so that the schema looks natural and can be safely augmented later.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # One table is enough for the base environment.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS aoci_balances (
            year INTEGER PRIMARY KEY,
            category TEXT NOT NULL,
            amount INTEGER NOT NULL   -- stored in thousands USD to keep integers
        )
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Values taken directly from the scenario table (TOTAL column, in thousands).
    data = [
        (2014, "total", -6980),   # balance at 31-Dec-2014
        (2015, "total", -8749),   # balance at 31-Dec-2015  (not strictly needed but useful)
        (2016, "total",  22137),  # balance at 31-Dec-2016  (not strictly needed but useful)
        (2017, "total",  18604),  # balance at 31-Dec-2017
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO aoci_balances (year, category, amount) VALUES (?, ?, ?)",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    # Remove existing DB to start fresh when script re-runs.
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
