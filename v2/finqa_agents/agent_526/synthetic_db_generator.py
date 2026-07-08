import argparse
import sqlite3

"""
synthetic_db_generator.py
------------------------
Creates a **very small** SQLite database that is JUST sufficient to answer the
question for the non-augmented environment:

    "In millions, what was the total asset retirement obligations as of
    December 31 2007 and 2008?"

Schema (minimal)
================
1. asset_retirement_obligations
   • year  INTEGER  (e.g. 2007, 2008)
   • amount_mn INTEGER  (amount in millions)

A few additional rows from adjacent years are also inserted so that the table
resembles a small historical series and is not trivially keyed to the two
years of interest.

The resulting database file is written to the path provided through the
``--output`` CLI argument (default: "synthetic_finance.db").
"""

EXTRA_ROWS = [
    (2005, 1_002),
    (2006, 1_044),
    (2007, 1_134),  # year of interest
    (2008,   965),  # year of interest
    (2009,   890),
]


def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS asset_retirement_obligations (
            year        INTEGER PRIMARY KEY,
            amount_mn   INTEGER NOT NULL
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO asset_retirement_obligations (year, amount_mn) VALUES (?, ?)",
        EXTRA_ROWS,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written.",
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
