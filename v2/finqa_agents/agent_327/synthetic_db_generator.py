#!/usr/bin/env python
"""
synthetic_db_generator.py
------------------------
Creates a minimal SQLite database that models the information required to
answer the question:

    "In 2008 what was the percentage change in the unrecognized tax benefits?"

For the basic (non-augmented) environment we only need two data points – the
beginning and ending balances of the company’s unrecognized tax benefits for
fiscal year 2008.  These are stored (in thousands of dollars) in the table
`unrecognized_tax_benefits`.

Schema
======
unrecognized_tax_benefits (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    fiscal_year       INTEGER NOT NULL,      -- e.g. 2008
    point_in_year     TEXT NOT NULL,         -- 'beginning' | 'ending'
    date              TEXT NOT NULL,         -- ISO date (YYYY-MM-DD) the amount relates to
    amount_thousands  INTEGER NOT NULL       -- value expressed in thousands
)

Only the rows strictly needed to compute the percentage change for 2008 are
inserted (January 1 and December 31).  Future, augmented generators can extend
this schema or add additional tables/rows as required.
"""

import argparse
import os
import sqlite3
from pathlib import Path


def create_database(db_path: str) -> None:
    """Create the SQLite database and populate it with the required data."""
    # Ensure the directory exists
    Path(db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)

    # Remove existing file for idempotency in local testing
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE unrecognized_tax_benefits (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year      INTEGER NOT NULL,
            point_in_year    TEXT    NOT NULL,
            date             TEXT    NOT NULL,
            amount_thousands INTEGER NOT NULL
        );
        """
    )

    # Insert the two key data points (amounts are in thousands of USD)
    rows = [
        (2008, "beginning", "2008-01-01", 7928),   # January 1, 2008 balance
        (2008, "ending",    "2008-12-31", 12416),  # December 31, 2008 balance
    ]
    cur.executemany(
        """INSERT INTO unrecognized_tax_benefits (
                fiscal_year, point_in_year, date, amount_thousands
            ) VALUES (?, ?, ?, ?);""",
        rows,
    )

    conn.commit()
    conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the synthetic SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
