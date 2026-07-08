import argparse
import sqlite3
import os

"""
synthetic_db_generator.py

Creates a tiny SQLite database that contains the information necessary to
answer the question:
    "What percentage of future minimum rental payments are due after 2022?"

Schema
======
lease_future_payments
---------------------
period TEXT PRIMARY KEY       e.g. "2018", "2023 - thereafter"
start_year INTEGER            first calendar year covered by the period
end_year   INTEGER            last calendar year covered by the period (9999 = open-ended)
amount_millions REAL          dollar amount in millions

Only the rows relevant to the task are inserted.  Additional complexity
will be introduced in the augmented version of the generator.
"""

def create_connection(db_path: str):
    """Create a SQLite connection to the given path, removing any existing DB."""
    if os.path.exists(db_path):
        os.remove(db_path)
    conn = sqlite3.connect(db_path)
    return conn


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE lease_future_payments (
            period TEXT PRIMARY KEY,
            start_year INTEGER NOT NULL,
            end_year   INTEGER NOT NULL,
            amount_millions REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the rows extracted from the 10-K table."""
    rows = [
        ("2018", 2018, 2018, 299),
        ("2019", 2019, 2019, 282),
        ("2020", 2020, 2020, 262),
        ("2021", 2021, 2021, 205),
        ("2022", 2022, 2022, 145),
        ("2023 - thereafter", 2023, 9999, 771),
        ("total", 2018, 9999, 1964),  # inserted for convenience
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO lease_future_payments(period, start_year, end_year, amount_millions) VALUES (?,?,?,?);",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database for lease payments question.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
