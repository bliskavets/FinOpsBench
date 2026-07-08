#!/usr/bin/env python3
"""
synthetic_db_generator.py

This script generates a *minimal* SQLite database that contains the numeric
information required to answer the question:
    "What was the percentage change in rent expenses included in selling, general
    and administrative expense from 2014 to 2015?"

Only a single table – `sgna_rent_expense` – is created.  It stores the rent
expense (in millions of USD) for each fiscal year that appears in the scenario
text.  Populating the table with the three rows (2014-2016) is enough for the
initial environment. More complexity will be introduced in
`synthetic_db_generator_augmented.py` later on.

The script accepts an `--output` argument pointing to the filename of the SQLite
DB (default: `synthetic_finance.db`).  Running it multiple times will **overwrite**
any existing database with the same name.
"""

import argparse
import os
import sqlite3
from pathlib import Path

DEFAULT_DB_FILENAME = "synthetic_finance.db"

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS sgna_rent_expense (
    year                INTEGER PRIMARY KEY,
    rent_expense_million REAL NOT NULL -- stored as the raw numeric amount in millions
);
"""

INSERT_SQL = """
INSERT OR REPLACE INTO sgna_rent_expense (year, rent_expense_million)
VALUES (?, ?);
"""

# Data derived from the scenario text
DATA_ROWS = [
    (2014, 59.0),
    (2015, 83.0),
    (2016, 109.0),
]

def build_database(db_path: Path):
    # Remove existing DB (clean slate) to ensure deterministic contents
    if db_path.exists():
        db_path.unlink()

    with sqlite3.connect(db_path.as_posix()) as conn:
        cur = conn.cursor()
        cur.execute(CREATE_TABLE_SQL)
        cur.executemany(INSERT_SQL, DATA_ROWS)
        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database for the task.")
    parser.add_argument("--output", default=DEFAULT_DB_FILENAME, help="Path of the SQLite DB to create (default: synthetic_finance.db)")
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists
    if db_path.parent != Path("."):
        os.makedirs(db_path.parent, exist_ok=True)

    build_database(db_path)
    print(f"Synthetic database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()