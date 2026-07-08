import argparse
import sqlite3
import os
from datetime import datetime

"""
This script generates a **minimal** SQLite database that is sufficient to
answer the question:
    "What was the 5-year return of the S&P 500 index?"

For the current (non-augmented) stage we only store the cumulative return
values that correspond to an initial $100 investment on 31-Dec-2010 and the
value five years later on 31-Dec-2015.  The agent (or the helper code in
`correct_plan.py`) will compute the percentage return from these two stored
figures.

Database: synthetic_finance.db (unless overridden by --output)
Table: index_cumulative_values
    - index_name (TEXT)
    - year        (INTEGER)  # using the year component of the date 31-Dec-XXXX
    - cumulative_value (REAL)  # value of the investment on that date in USD

Two additional (non-essential) rows are inserted for other indices to make
the table look a tad more realistic, but they are not required by the core
solution.
"""

def create_connection(db_path: str):
    # Remove the file if it already exists to generate a fresh DB each run
    if os.path.exists(db_path):
        os.remove(db_path)
    conn = sqlite3.connect(db_path)
    return conn


def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE index_cumulative_values (
            index_name TEXT NOT NULL,
            year INTEGER NOT NULL,
            cumulative_value REAL NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    conn.commit()


def insert_sample_data(conn: sqlite3.Connection):
    data = [
        # Data needed for the answer
        ("S&P 500", 2010, 100.00),
        ("S&P 500", 2015, 180.67),
        # A few extra distractions / realism
        ("KBW Bank Index", 2010, 100.00),
        ("KBW Bank Index", 2015, 154.71),
        ("JPMorgan Chase", 2010, 100.00),
        ("JPMorgan Chase", 2015, 177.40),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO index_cumulative_values (index_name, year, cumulative_value) VALUES (?, ?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for the 5-year return task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_tables(conn)
        insert_sample_data(conn)
    finally:
        conn.close()

    # Provide a tiny bit of feedback if run manually
    print(f"Synthetic database created at {args.output} – {datetime.now().isoformat(timespec='seconds')}")


if __name__ == "__main__":
    main()
