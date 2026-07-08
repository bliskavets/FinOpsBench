import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Synthetic Database Generator (basic version)
# ---------------------------------------------------------------------------
# This script creates a minimal SQLite database that contains only the data
# required to compute the percent change in the company’s cash, cash
# equivalents and marketable securities between 2005 and 2006.
# ---------------------------------------------------------------------------


def create_schema(conn: sqlite3.Connection):
    """Create the database schema necessary for this task."""
    cursor = conn.cursor()

    # A very small schema: one table that stores end-of-year cash balances.
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_positions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,
            cash_balance_musd REAL NOT NULL  -- balance in millions of USD
        );
        """
    )
    conn.commit()


def populate_seed_data(conn: sqlite3.Connection):
    """Insert the specific rows needed to answer the target question."""
    cursor = conn.cursor()

    # Remove any existing rows to keep the script idempotent.
    cursor.execute("DELETE FROM financial_positions;")

    # Data derived from the scenario description.
    seed_rows = [
        (2005, 407.5),  # cash, cash equivalents and marketable securities at 12/31/2005
        (2006, 761.8),  # cash, cash equivalents and marketable securities at 12/31/2006
    ]

    cursor.executemany(
        "INSERT INTO financial_positions (fiscal_year, cash_balance_musd) VALUES (?, ?);",
        seed_rows,
    )
    conn.commit()


def main(db_path: str):
    # Ensure the parent directory exists.
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for agent tasks.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    main(args.output)
