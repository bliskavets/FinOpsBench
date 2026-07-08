import argparse
import sqlite3
from pathlib import Path
import random

"""
synthetic_db_generator.py

This script creates a small SQLite database that captures the severance-related
accrued liabilities for several fiscal years.  Only a subset of the rows are
actually needed to answer the target question (specifically 2008 and 2007),
but we also insert a few distractor years so that an agent has to retrieve the
correct rows rather than naively grabbing the first two numbers it sees.

Usage
-----
python synthetic_db_generator.py --output synthetic_finance.db
"""

def create_schema(con: sqlite3.Connection):
    cur = con.cursor()

    # One table is sufficient for the minimal environment.
    cur.execute(
        """
        CREATE TABLE severance_liabilities (
            year INTEGER PRIMARY KEY,
            liability_usd INTEGER NOT NULL
        );
        """
    )
    con.commit()


def populate_data(con: sqlite3.Connection):
    cur = con.cursor()

    # Ground-truth numbers needed for the answer
    liabilities = {
        2008: 63863,
        2007: 56172,

        # A few additional (irrelevant) years to make the DB look realistic
        2006: 48900,
        2009: 67010,
        2010: 70250,
    }

    # Shuffle insertion order so that rowid order is unpredictable
    items = list(liabilities.items())
    random.shuffle(items)

    cur.executemany(
        "INSERT INTO severance_liabilities (year, liability_usd) VALUES (?, ?);",
        items,
    )
    con.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to sqlite file that will be created/overwritten.",
    )
    args = parser.parse_args()

    # Ensure parent directories exist
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    # (Over)write database
    con = sqlite3.connect(args.output)
    try:
        create_schema(con)
        populate_data(con)
    finally:
        con.close()


if __name__ == "__main__":
    main()