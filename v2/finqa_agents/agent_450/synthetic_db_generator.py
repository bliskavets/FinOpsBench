import argparse
import sqlite3
from pathlib import Path

"""
This script creates a minimal SQLite database that contains the
information required to answer the question:
"Did the fair value of derivative receivables increase from 2017 to 2018?"

Database file (default): synthetic_finance.db
Schema:
    derivative_receivables (
        year INTEGER PRIMARY KEY,
        fair_value_billion REAL  -- fair value reported, in USD billions
    )

Only the data points that are strictly necessary for answering the
question are inserted. Additional unrelated tables will be added later
in the augmented version.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS derivative_receivables (
            year INTEGER PRIMARY KEY,
            fair_value_billion REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic data matching the scenario description."""
    cur = conn.cursor()
    data = [
        (2017, 56.5),  # $56.5 billion at 2017 year-end
        (2018, 54.2),  # $54.2 billion at 2018 year-end
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO derivative_receivables (year, fair_value_billion) VALUES (?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to create.",
    )
    args = parser.parse_args()

    # Ensure directory exists
    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start fresh each time

    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        populate_data(conn)

    print(f"Synthetic database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
