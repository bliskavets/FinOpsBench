import argparse
import os
import sqlite3
from typing import List, Tuple


RSU_VALUES: List[Tuple[int, float]] = [
    # year, total grant-date fair value (in millions, consistent with narrative)
    (2013, 9.0),
    (2014, 11.0),
    (2015, 12.0),
]


def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema needed to answer the question."""
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS rsu_vested_fair_values (
            year INTEGER PRIMARY KEY,
            total_grant_date_fair_value REAL NOT NULL
        )
        """
    )
    conn.commit()


def populate_static_data(conn: sqlite3.Connection):
    """Populate the table with the synthetic values extracted from the scenario."""
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO rsu_vested_fair_values (year, total_grant_date_fair_value) VALUES (?, ?)",
        RSU_VALUES,
    )
    conn.commit()


def build_database(output_path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        populate_static_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path of the SQLite database to generate.")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
