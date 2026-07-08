import argparse
import os
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------- #
# Synthetic DB Generator for the "severance expense" scenario
# ---------------------------------------------------------------------------- #
# This script builds the minimal SQLite database necessary to answer the
# question: "what was the percent of the incremental severance expense in 2009"
# ---------------------------------------------------------------------------- #

DATA_ROWS = [
    # year, incremental severance expense, total severance expenses
    (2007, -3418.0, 21284.0),
    (2008,  2643.0, 32997.0),
    (2009,  3471.0, 135113.0),
]

def build_database(db_path: str) -> None:
    """Create the SQLite database and populate it with synthetic data."""
    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    # If the DB already exists, remove it to start fresh
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE severance_expenses (
            year INTEGER PRIMARY KEY,
            incremental REAL NOT NULL,
            total REAL NOT NULL
        )
        """
    )

    # Insert rows
    cur.executemany(
        "INSERT INTO severance_expenses (year, incremental, total) VALUES (?, ?, ?)",
        DATA_ROWS,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Synthetic DB generator for finance scenario")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
