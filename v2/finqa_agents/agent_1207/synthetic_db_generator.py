import argparse
import os
import sqlite3
from typing import List, Tuple

"""
Synthetic DB Generator
----------------------
This script builds the minimal SQLite database required to answer the question:
    "What was the ratio of the Devon 2019’s cumulative translation adjustments included in accumulated other comprehensive income for 2005 to 2004?"

To answer the question we only need the balances of the cumulative translation adjustments for the
relevant years (2004-2007).  The database therefore contains a single table with those values.
"""

def _build_schema(conn: sqlite3.Connection) -> None:
    """Create the table that will hold translation-adjustment balances."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS translation_adjustments (
            year INTEGER PRIMARY KEY,
            balance_millions REAL NOT NULL
        );
        """
    )


def _seed_data(conn: sqlite3.Connection, rows: List[Tuple[int, float]]) -> None:
    """Insert the synthetic rows needed for the task."""
    conn.executemany(
        "INSERT OR REPLACE INTO translation_adjustments (year, balance_millions) VALUES (?, ?);",
        rows,
    )


def create_database(db_path: str) -> None:
    """Create the SQLite database at *db_path* with the required schema and data."""
    # Ensure the target directory exists.
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        _build_schema(conn)
        # Data taken directly from the scenario table (amounts expressed in millions).
        rows = [
            (2004, 1054.0),
            (2005, 1216.0),
            (2006, 1219.0),
            (2007, 2566.0),
        ]
        _seed_data(conn, rows)
        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)
    print(f"Synthetic finance database created at: {args.output}")


if __name__ == "__main__":
    main()
