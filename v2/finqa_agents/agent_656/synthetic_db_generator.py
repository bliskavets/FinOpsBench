import argparse
import sqlite3
from pathlib import Path

"""Synthetic database generator for warranty reserve balances.
Creates a single table `warranty_reserve_balances` that keeps the opening and
closing reserve balances for each fiscal year.  This information is enough to
allow downstream tools to compute the percentage change for a given year.

Table: warranty_reserve_balances
--------------------------------
Columns:
  - year INTEGER PRIMARY KEY : The fiscal year (e.g. 2006)
  - opening_balance REAL     : Balance at the very beginning of the year (in thousands)
  - closing_balance REAL     : Balance at the very end of the year (in thousands)

Only the rows necessary to correctly answer the question have to exist, but we
can also add a couple of distractor years so that agents have to pick the right
one.  Still, the 2006 row is mandatory because the question asks about that
year.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS warranty_reserve_balances (
            year INTEGER PRIMARY KEY,
            opening_balance REAL NOT NULL,
            closing_balance REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert minimal and a few extra rows into the table."""
    rows = [
        (2004, 600, 780),   # irrelevant, distractor year
        (2005, 780, 751),   # irrelevant, distractor year
        (2006, 751, 996),   # THE relevant year
        (2007, 996, 3716),  # future year, irrelevant but plausible
        (2008, 3716, 8203)  # another distractor
    ]
    cur = conn.cursor()
    cur.executemany(
        """INSERT OR REPLACE INTO warranty_reserve_balances (year, opening_balance, closing_balance)
               VALUES (?, ?, ?);""",
        rows
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for warranty reserve scenario.")
    parser.add_argument('--output', default='synthetic_finance.db', help='Output path for the sqlite database file.')
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # ensure fresh build

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()