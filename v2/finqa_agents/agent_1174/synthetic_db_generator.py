import argparse
import sqlite3
from pathlib import Path

"""
Synthetic DB Generator for the financial scenario.
Creates a minimal SQLite database containing only the information
necessary to compute the percentage decrease in deferred compensation
and benefit liability between 2017 and 2018.

Table Structure
---------------
1. deferred_comp_benefit_liability
   - year INTEGER PRIMARY KEY
   - amount REAL   -- amounts are in millions

Only two rows are strictly required for the task (2017, 2018) but a few
additional decoy rows for other years are inserted to avoid a trivial
single-row lookup.
"""

def create_connection(db_path: Path):
    """Create a SQLite connection (and file, if it does not yet exist)."""
    conn = sqlite3.connect(db_path)
    # Enable foreign keys just in case we extend the schema later.
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def create_tables(conn: sqlite3.Connection):
    """Create the tables required for this scenario."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS deferred_comp_benefit_liability (
            year INTEGER PRIMARY KEY,
            amount REAL NOT NULL  -- stored in millions
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Insert the synthetic data relevant to the scenario."""
    data = [
        (2015, 205.7),   # irrelevant historical data (decoy)
        (2016, 218.9),   # irrelevant historical data (decoy)
        (2017, 213.2),   # value used for the calculation
        (2018, 196.2),   # value used for the calculation
        (2019, 190.4),   # future data (decoy)
    ]

    conn.executemany(
        """
        INSERT INTO deferred_comp_benefit_liability (year, amount)
        VALUES (?, ?)
        ON CONFLICT(year) DO UPDATE SET amount = excluded.amount;
        """,
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("synthetic_finance.db"),
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    args.output.parent.mkdir(parents=True, exist_ok=True)

    # Remove existing DB file to start fresh (optional, for idempotency)
    if args.output.exists():
        args.output.unlink()

    conn = create_connection(args.output)
    try:
        create_tables(conn)
        seed_data(conn)
    finally:
        conn.close()

    print(f"Synthetic database created at: {args.output.resolve()}")


if __name__ == "__main__":
    main()
