#!/usr/bin/env python3
"""
synthetic_db_generator.py

Creates a minimal SQLite database that contains exactly the information
needed to answer the sample question:
    "what is the fluctuation of the credit spread in 2008 and 2009 , in basis points?"

The database contains a single table – `debit_valuation_adjustment_sensitivity` –
which stores, for each year, JPMorgan Chase's debit-valuation-adjustment (DVA)
expressed as the revenue impact (in millions of USD) of a one-basis-point
parallel increase in the Firm's own credit spread.

Only the two rows that are required for the computation (years 2008 and 2009)
are inserted at this stage.  Later, in the augmented version of the generator,
additional tables and rows will be added to make the task harder for an agent.

The script accepts a single optional argument `--output` that specifies the
file name of the SQLite DB to create (defaults to `synthetic_finance.db`).
"""

import argparse
import sqlite3
from pathlib import Path

DEFAULT_DB_NAME = "synthetic_finance.db"

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS debit_valuation_adjustment_sensitivity (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    year INTEGER NOT NULL,
    sensitivity_musd REAL NOT NULL  -- in millions of USD per 1-bp move
);
"""

INSERT_ROWS = [
    (2008, 37.0),  # 37 million USD per 1-bp increase as of 31-Dec-2008
    (2009, 39.0),  # 39 million USD per 1-bp increase as of 31-Dec-2009
]


def build_database(db_path: Path):
    """Create the SQLite database with the minimal required content."""
    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()
    cur.executescript(CREATE_TABLE_SQL)
    cur.executemany(
        "INSERT INTO debit_valuation_adjustment_sensitivity (year, sensitivity_musd) VALUES (?, ?)",
        INSERT_ROWS,
    )
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for credit-spread question")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(DEFAULT_DB_NAME),
        help="SQLite DB file to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic database created at {args.output.resolve()}")


if __name__ == "__main__":
    main()
