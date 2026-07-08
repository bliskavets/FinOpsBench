import argparse
import sqlite3
from pathlib import Path

"""
This script creates a minimal SQLite database that contains the data
necessary to answer the question:
    "What is the percent change of benefits expected to be paid between 2017 and 2018?"

The information required is the expected benefit payments for the years
2017 and 2018.  We model this with a single table `benefit_payments` that
stores the year and the corresponding amount (in millions of dollars).

Only the data points that are strictly needed to compute the answer are
inserted, but a few additional rows (2019-2025) are also included so the
database looks realistic and can be later extended if needed.
"""

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    # Drop table if it already exists to allow re-running the generator.
    cur.execute("DROP TABLE IF EXISTS benefit_payments;")
    # Simple schema: one row per year, amount stored as REAL (millions of USD)
    cur.execute(
        """
        CREATE TABLE benefit_payments (
            year INTEGER PRIMARY KEY,
            amount_millions REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    payments = [
        (2017, 4.5),
        (2018, 4.0),
        (2019, 4.0),
        (2020, 4.6),
        (2021, 4.5),
        # The original disclosure aggregates 2021-2025, but we can insert
        # an averaged placeholder for demonstration purposes.
        (2022, 8.9),
        (2023, 9.0),
        (2024, 8.8),
        (2025, 9.4),
    ]
    conn.executemany(
        "INSERT INTO benefit_payments (year, amount_millions) VALUES (?, ?);",
        payments,
    )
    conn.commit()


def main(db_path: Path):
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("synthetic_finance.db"),
        help="Path where the SQLite database should be stored.",
    )
    args = parser.parse_args()

    main(args.output)
