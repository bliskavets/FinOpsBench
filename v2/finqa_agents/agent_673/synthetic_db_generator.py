import argparse
import sqlite3
from pathlib import Path

"""
This script creates a synthetic SQLite database which models Goldman Sachs' lending
commitments.  The database is *minimal*: it only contains the information necessary
to answer the question about the growth rate of the "held for investment" lending
commitments between 2017 and 2018, plus a handful of distractor rows so that the
schema looks realistic.

Schema
======
Table: lending_commitments
-------------------------------------------
category            TEXT        -- e.g., "held for investment"
reporting_year      INTEGER     -- calendar year that the balance refers to
amount_millions     INTEGER     -- balance in millions of USD

A composite primary key (category, reporting_year) enforces uniqueness.
"""

def create_db(db_path: Path):
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists so that the script is idempotent
    cur.execute("DROP TABLE IF EXISTS lending_commitments")

    # Create the table
    cur.execute(
        """
        CREATE TABLE lending_commitments (
            category TEXT NOT NULL,
            reporting_year INTEGER NOT NULL,
            amount_millions INTEGER NOT NULL,
            PRIMARY KEY (category, reporting_year)
        )
        """
    )

    # Insert the minimal set of rows required to compute the answer + some noise
    rows = [
        # Required rows (the ones the answer depends on)
        ("held for investment", 2018, 120_997),
        ("held for investment", 2017, 124_504),
        # Distractor rows – same years different categories
        ("held for sale", 2018, 8_602),
        ("held for sale", 2017, 9_838),
        ("at fair value", 2018, 7_983),
        ("at fair value", 2017, 9_404),
        # Extra noise rows – other years so that agents need to filter correctly
        ("held for investment", 2016, 115_000),
        ("held for investment", 2019, 118_500),
        ("held for sale", 2016, 7_950),
    ]

    cur.executemany(
        "INSERT INTO lending_commitments (category, reporting_year, amount_millions) VALUES (?, ?, ?)",
        rows,
    )

    conn.commit()
    conn.close()


def parse_args():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for testing agents.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved (default: synthetic_finance.db)",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    db_path = Path(args.output)
    create_db(db_path)


if __name__ == "__main__":
    main()
