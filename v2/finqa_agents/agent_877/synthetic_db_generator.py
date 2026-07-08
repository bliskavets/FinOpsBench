import argparse
import sqlite3
import os

"""
This script creates a **minimal** SQLite database that is sufficient to answer the
question:

    "in millions for 2015 , 2014 , and 2013 , what were the largest amount of debt securities and loans?"

Schema (only what is strictly required for the current step):
----------------------------------------------------------------------
Table: investing_lending_results
    category          TEXT     -- e.g. "debt securities and loans"
    year              INTEGER  -- 2013 / 2014 / 2015
    amount_millions   INTEGER  -- numeric value (already in millions)

Only the three rows that are essential for the answer are inserted.

NOTE:  In later, augmented steps we will extend this database with more
       tables and misleading rows.  For now we keep it minimal so that the
       initial-stage tools/plans work in a deterministic manner.
"""

def create_db(db_path: str):
    # Remove existing db if present to ensure idempotency during regeneration
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create schema
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE investing_lending_results (
            category TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount_millions INTEGER NOT NULL,
            PRIMARY KEY (category, year)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate with the essential data points
    # ------------------------------------------------------------------
    data = [
        ("debt securities and loans", 2015, 1655),
        ("debt securities and loans", 2014, 2264),
        ("debt securities and loans", 2013, 2044),
    ]
    cur.executemany(
        "INSERT INTO investing_lending_results (category, year, amount_millions) VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
