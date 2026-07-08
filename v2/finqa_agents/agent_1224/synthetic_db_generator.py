import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py

This script builds a minimal SQLite database that contains the exact
information necessary to answer the question:
"What was the percentage increase in cash dividend from 2015 to 2016?"

Schema
------
Table: dividends
    year        INTEGER  -- fiscal year
    amount_usd  REAL     -- cash dividend per ordinary share (USD)

Only the 2015 and 2016 rows are inserted because those are the only
years required for the calculation at this stage.  Additional noise and
complexity will be introduced in the augmented generator later in the
pipeline.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Drop the table if it already exists to allow re-running the script
    cur.execute("DROP TABLE IF EXISTS dividends")

    cur.execute(
        """
        CREATE TABLE dividends (
            year INTEGER PRIMARY KEY,
            amount_usd REAL NOT NULL
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the dividend amounts for 2015 and 2016."""
    data = [
        (2015, 0.25),  # $0.25 per ordinary share in 2015
        (2016, 0.29),  # $0.29 per ordinary share in 2016
    ]
    conn.executemany("INSERT INTO dividends (year, amount_usd) VALUES (?, ?)", data)
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written",
    )
    args = parser.parse_args()

    # Ensure parent directories exist
    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Connect to SQLite and build the DB
    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()