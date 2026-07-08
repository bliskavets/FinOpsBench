#!/usr/bin/env python3
"""
synthetic_db_generator.py
-------------------------
Creates a small SQLite database that models the figures needed to
answer the question:
    "What was the percent of the change in the unrecognized tax benefits from 2008 to 2009?"

The schema is intentionally minimal for the initial version – it only
contains the data strictly required for the calculation so that later
stages (augmented version) can elaborate on it.

Schema:
    unrecognized_tax_benefits (
        year INTEGER PRIMARY KEY,
        balance_million_usd REAL  -- year-end balance in millions USD
    )

The data inserted:
    2008 : 86.0
    2009 : 77.0

Usage
-----
python synthetic_db_generator.py --output synthetic_finance.db
"""
import argparse
import sqlite3
from pathlib import Path


DATA = [
    (2008, 86.0),
    (2009, 77.0),
]

def build_database(db_path: Path):
    # Remove the file if it already exists to guarantee idempotency
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE unrecognized_tax_benefits (
            year INTEGER PRIMARY KEY,
            balance_million_usd REAL NOT NULL
        );
        """
    )

    # Insert required rows
    cur.executemany(
        "INSERT INTO unrecognized_tax_benefits (year, balance_million_usd) VALUES (?, ?);",
        DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to create the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()