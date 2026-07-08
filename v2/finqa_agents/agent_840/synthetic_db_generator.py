"""Synthetic database generator for the initial (non-augmented) environment.

This script builds a very small SQLite database that contains only the
information necessary to compute the answer to the task:
    "What were total specific reserves in the ALLL in billions at
     December 31, 2014 and December 31, 2013 for the total TDR portfolio?"

The database will contain one table – specific_reserves – with the
following schema:
    specific_reserves(
        year INTEGER PRIMARY KEY,
        amount_billion REAL  -- stored in billions of USD
    )

For the purposes of this task we need two rows:
    2014  |  0.4
    2013  |  0.5

The database is intentionally tiny at this stage; additional complexity
will be introduced later in the augmented generator.
"""

import argparse
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = "synthetic_finance.db"

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS specific_reserves (
    year INTEGER PRIMARY KEY,
    amount_billion REAL
);
"""

INSERT_ROWS_SQL = """
INSERT OR REPLACE INTO specific_reserves (year, amount_billion) VALUES
    (2014, 0.4),
    (2013, 0.5);
"""

def build_database(db_path: Path):
    """Create the SQLite DB and populate it with minimal data."""
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        cur.executescript(CREATE_TABLE_SQL)
        cur.executescript(INSERT_ROWS_SQL)
        conn.commit()
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Path where the SQLite database will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()