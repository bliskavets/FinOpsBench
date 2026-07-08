import argparse
import sqlite3

"""
synthetic_db_generator.py
------------------------
Creates a minimal SQLite database that contains just enough data to
answer the question:
    "What was the percentage change in per diluted share earnings as adjusted
     from 2009 to 2010?"

Schema
======
Table: earnings_per_share
    year  INTEGER  -- fiscal year
    type  TEXT     -- descriptor (e.g. 'as_reported', 'adjusted')
    value REAL     -- dollar value per diluted share

Only the rows strictly necessary for the task are inserted, keeping this
first-stage environment intentionally simple.  More distracting data and
split tables will be introduced in the augmented generator.
"""

def build_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Ensure idempotency: drop if exists
    cur.execute("DROP TABLE IF EXISTS earnings_per_share")

    cur.execute(
        """
        CREATE TABLE earnings_per_share (
            year  INTEGER,
            type  TEXT,
            value REAL,
            PRIMARY KEY (year, type)
        )
        """
    )

    rows = [
        (2010, "adjusted", 2.36),
        (2009, "adjusted", 1.96),
        (2008, "adjusted", 1.74),
        (2010, "as_reported", 2.96),
        (2009, "as_reported", 2.05),
        (2008, "as_reported", 1.62),
    ]

    cur.executemany(
        "INSERT INTO earnings_per_share (year, type, value) VALUES (?, ?, ?)", rows
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate synthetic SQLite DB with minimal financial data"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
