import argparse
import sqlite3
import os
from datetime import datetime


def create_database(db_path: str):
    # Remove existing database if it exists (idempotent generation)
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Table storing number of doors by geographic location for the wholesale segment
    cur.execute(
        """
        CREATE TABLE wholesale_doors (
            location TEXT PRIMARY KEY,
            doors INTEGER NOT NULL,
            as_of_date TEXT NOT NULL
        );
        """
    )

    # Data extracted from the 10-K narrative (for March 29 2014)
    doors_data = [
        ("the americas", 6459, "2014-03-29"),
        ("europe", 4864, "2014-03-29"),
        ("asia", 130, "2014-03-29"),
    ]

    cur.executemany(
        "INSERT INTO wholesale_doors (location, doors, as_of_date) VALUES (?, ?, ?);",
        doors_data,
    )

    # Optionally store the stated total in a separate metadata table (useful later for cross-checks)
    cur.execute(
        """
        CREATE TABLE stated_totals (
            metric TEXT PRIMARY KEY,
            value INTEGER NOT NULL,
            as_of_date TEXT NOT NULL
        );
        """
    )
    cur.execute(
        "INSERT INTO stated_totals (metric, value, as_of_date) VALUES (?, ?, ?);",
        ("doors_total_wholesale", 11453, "2014-03-29"),
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate synthetic SQLite DB for Ralph Lauren wholesale doors example."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    create_database(args.output)
    print(f"Synthetic database created at {args.output}")