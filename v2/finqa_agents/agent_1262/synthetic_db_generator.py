import argparse
import os
import sqlite3
from typing import List, Tuple

def create_schema(conn: sqlite3.Connection):
    """Create tables needed for the synthetic finance database."""
    cursor = conn.cursor()
    # Drop if exists for idempotency during local tests
    cursor.execute("DROP TABLE IF EXISTS regulatory_liabilities")

    cursor.execute(
        """
        CREATE TABLE regulatory_liabilities (
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            amount REAL NOT NULL,
            PRIMARY KEY (year, category)
        )
        """
    )
    conn.commit()


def insert_data(conn: sqlite3.Connection):
    """Populate the database with the minimal data required to answer the question.

    The values are taken from the scenario table embedded in the description.
    We purposefully include both 2017 and 2016 figures to allow for potential
    date-based filtering tools later on.
    """

    data_2017: List[Tuple[int, str, float]] = [
        (2017, "income taxes recovered through rates", 1242),
        (2017, "removal costs recovered through rates", 315),
        (2017, "pension and other postretirement benefit balancing accounts", 48),
        (2017, "other", 59),
        (2017, "total regulatory liabilities", 1664),  # convenience row
    ]

    data_2016: List[Tuple[int, str, float]] = [
        (2016, "income taxes recovered through rates", 2014),
        (2016, "removal costs recovered through rates", 316),
        (2016, "pension and other postretirement benefit balancing accounts", 55),
        (2016, "other", 32),
        (2016, "total regulatory liabilities", 403),
    ]

    cursor = conn.cursor()
    cursor.executemany(
        "INSERT INTO regulatory_liabilities (year, category, amount) VALUES (?,?,?)",
        data_2017 + data_2016,
    )
    conn.commit()


def build_database(db_path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        insert_data(conn)


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic finance database created at {args.output}")


if __name__ == "__main__":
    main()
