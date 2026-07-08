import argparse
import sqlite3

"""
This script builds a **minimal** synthetic SQLite database containing exactly the
information required to compute the answer to the question:
    "What percentage of future minimum lease payments under the capital lease
     obligations is due in 2019?"

Schema
------
capital_lease_future_payments
    year        TEXT   Primary key. A label for the year bucket (e.g. '2015',
                       'thereafter', 'total minimum lease payments', etc.)
    amount      REAL   Dollar amount (in thousands) associated with the year
                       bucket. Negative numbers may appear for adjustment
                       rows, but they are irrelevant to our particular query.

Only the rows that are *strictly* necessary to answer the question are
populated so far:
    • 2019                         – 50331
    • total minimum lease payments – 468218

More rows can be added later if needed, but they are not required for the
initial solution pathway.
"""

def create_connection(db_path: str):
    """Creates a SQLite connection (and database file if it doesn't exist)."""
    conn = sqlite3.connect(db_path)
    return conn


def build_schema(conn: sqlite3.Connection):
    """Creates the necessary table for the synthetic finance scenario."""
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS capital_lease_future_payments (
            year TEXT PRIMARY KEY,
            amount REAL NOT NULL
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Inserts the minimal set of rows required to answer the target question."""
    payments = [
        ("2019", 50331.0),
        ("total minimum lease payments", 468218.0),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO capital_lease_future_payments (year, amount) VALUES (?, ?)",
        payments,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for capital lease scenario")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        build_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
