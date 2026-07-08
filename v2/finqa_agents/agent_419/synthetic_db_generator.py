"""Synthetic database generator (step 2)

Creates a minimal SQLite file that contains exactly the data required to
answer the question: What were the average yearly capital expenditures for
Corporate (in millions) over 2015 and 2014?

Schema
------
capital_expenditures
    segment            TEXT
    year               INTEGER
    amount_millions    REAL

Only the three years for the Corporate segment are inserted.  (The 2013
figure is present even though it is not strictly required; it makes the data
look a little more realistic and does not interfere with computing the two-
year average that the subsequent tools & plans will perform.)
"""

import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
CORPORATE_DATA = [
    ("Corporate", 2015, 25.0),
    ("Corporate", 2014, 48.0),
    ("Corporate", 2013, 58.0),  # extra context
]


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS capital_expenditures (
            segment TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount_millions REAL NOT NULL,
            PRIMARY KEY (segment, year)
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT OR REPLACE INTO capital_expenditures (segment, year, amount_millions)
        VALUES (?, ?, ?)
        """,
        CORPORATE_DATA,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite file to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure parent directory exists if a path is given
    db_path = Path(args.output)
    if db_path.parent != Path(""):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
