import argparse
import sqlite3
from pathlib import Path
import os
import random

"""
synthetic_db_generator.py

Creates a lightweight SQLite database that stores indemnification & repurchase
liability balances by year.  Only the two years that are essential for
answering the question (2010 and 2011) are required, but we insert a few extra
rows (2008, 2009, 2012) as harmless distractors so that the agent is forced to
pick the correct years via the provided tool abstractions in the next steps.

Table definitions
-----------------
1. liabilities_yearly
   -------------------------------------------------------------
   | year (INTEGER, PRIMARY KEY) | liability_million (REAL) |
   -------------------------------------------------------------
   Stores the year–end liability balance in millions of dollars.

2. liability_meta (harmless noise for realism)
   --------------------------------------------
   | year INTEGER | note TEXT |
   --------------------------------------------
   Supplies an optional descriptive note.  It is *not* needed to solve the
   task but is useful to make the DB look less trivial.

Usage
-----
python synthetic_db_generator.py --output synthetic_finance.db
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Core table required for the task
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS liabilities_yearly (
            year INTEGER PRIMARY KEY,
            liability_million REAL NOT NULL
        );
        """
    )

    # A secondary table to add some distraction/realism
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS liability_meta (
            year INTEGER,
            note TEXT,
            FOREIGN KEY(year) REFERENCES liabilities_yearly(year)
        );
        """
    )
    conn.commit()


def populate_core_data(conn: sqlite3.Connection):
    """Insert the liability balances for several years.  Only 2010 & 2011 are
    relevant to the target question, but we include extras so that the agent
    cannot simply take the first two rows it encounters.
    """
    core_rows = [
        (2008, 310.0),  # noise
        (2009, 295.0),  # noise
        (2010, 294.0),  # crucial value (denominator)
        (2011, 130.0),  # crucial value (numerator)
        (2012, 120.0),  # noise
    ]
    conn.executemany(
        "INSERT OR REPLACE INTO liabilities_yearly(year, liability_million) VALUES (?, ?);",
        core_rows,
    )
    conn.commit()


def populate_meta(conn: sqlite3.Connection):
    """Populate the secondary table with random comment strings."""
    sample_notes = [
        "pre-crisis levels stabilised",
        "management adjustment",
        "portfolio runoff impact",
        "market conditions variance",
        "updated economic outlook",
    ]
    cur = conn.cursor()
    for year in [2008, 2009, 2010, 2011, 2012]:
        cur.execute(
            "INSERT OR REPLACE INTO liability_meta(year, note) VALUES (?, ?);",
            (year, random.choice(sample_notes)),
        )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    out_path = Path(args.output).expanduser().resolve()
    if out_path.parent:
        os.makedirs(out_path.parent, exist_ok=True)

    conn = sqlite3.connect(out_path)
    try:
        create_schema(conn)
        populate_core_data(conn)
        populate_meta(conn)
    finally:
        conn.close()

    print(f"Synthetic finance database created at {out_path}")


if __name__ == "__main__":
    main()
