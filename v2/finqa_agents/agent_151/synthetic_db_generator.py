import argparse
import os
import sqlite3
from pathlib import Path


"""
Synthetic DB Generator (minimal version)
----------------------------------------
Creates a SQLite database that stores the balances of the various off-balance-sheet
guarantees for two reporting years (2012 and 2013).  The data correspond to the
figures provided in the scenario description.

Table: guarantee_balances
    id               INTEGER PRIMARY KEY AUTOINCREMENT
    guarantee_type   TEXT      -- e.g., "stable value protection"
    year             INTEGER   -- 2012, 2013, etc.
    amount_millions  REAL      -- numeric value reported in millions

Only the information needed to compute the percentage change for the question is
strictly necessary, but we add the other guarantee types present in the table to
make the database slightly more realistic and to avoid hard-coding knowledge of
which rows matter at later stages.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS guarantee_balances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guarantee_type TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount_millions REAL NOT NULL
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Insert the hard-coded financial data into the table."""

    rows = [
        # guarantee_type, year, amount (in millions)
        ("indemnified securities financing", 2013, 320_078),
        ("indemnified securities financing", 2012, 302_341),
        ("stable value protection", 2013, 24_906),
        ("stable value protection", 2012, 33_512),
        ("asset purchase agreements", 2013, 4_685),
        ("asset purchase agreements", 2012, 5_063),
        ("standby letters of credit", 2013, 4_612),
        ("standby letters of credit", 2012, 4_552),
    ]

    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO guarantee_balances (guarantee_type, year, amount_millions)
        VALUES (?, ?, ?);
        """,
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate the synthetic_finance.db SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)

    # Ensure the parent directory exists
    if db_path.parent != Path(""):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    # Delete any existing DB at that path so we start clean
    if db_path.exists():
        os.remove(db_path)

    # Create & populate the database
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        seed_data(conn)
        print(f"Synthetic finance DB created at: {db_path.resolve()}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
