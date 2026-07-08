#!/usr/bin/env python3
"""
synthetic_db_generator.py

Creates a minimal SQLite database that contains exactly the data points needed to
answer the question:
    "In 2013, what was the balance in the investment securities portfolio
    WITHOUT HTM securities, in US$ billions?"

Schema (minimal version)
-----------------------
1. investment_portfolio
       year INTEGER  -- calendar year
       measurement TEXT  -- 'period_end' or 'average'
       amount_millions REAL  -- value expressed in millions of US dollars

2. htm_balances
       year INTEGER  -- calendar year
       amount_billions REAL  -- HTM balance expressed in billions of US dollars

Only a subset of rows necessary for the computation is inserted, but we also add
some extra years so that simple hard-coding by year is discouraged.

The generator is deterministic so that repeated executions always yield the same
database.
"""
import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Synthetic data to populate the database
# ---------------------------------------------------------------------------
INVESTMENT_PORTFOLIO_ROWS = [
    # year, measurement, amount_millions
    (2011, "period_end", 355_605),
    (2012, "period_end", 365_421),
    (2013, "period_end", 347_562),
    (2011, "average", 330_885),
    (2012, "average", 358_029),
    (2013, "average", 353_712),
]

HTM_BALANCE_ROWS = [
    # year, amount_billions
    (2011, 0.0),  # "not material" in the source text
    (2012, 0.0),
    (2013, 24.0),
]


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS investment_portfolio (
            year INTEGER NOT NULL,
            measurement TEXT NOT NULL,
            amount_millions REAL NOT NULL,
            PRIMARY KEY (year, measurement)
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS htm_balances (
            year INTEGER PRIMARY KEY,
            amount_billions REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO investment_portfolio (year, measurement, amount_millions) VALUES (?, ?, ?);",
        INVESTMENT_PORTFOLIO_ROWS,
    )
    cur.executemany(
        "INSERT OR REPLACE INTO htm_balances (year, amount_billions) VALUES (?, ?);",
        HTM_BALANCE_ROWS,
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()

    print(f"Synthetic database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
