import argparse
import sqlite3
import os

"""
This script creates a **minimal** synthetic SQLite database that is sufficient to
derive the answer to the question:
"What was the percentage decrease of state and local income taxes after federal
income tax effects from 2002 to 2003?"

Only the information strictly necessary to compute the answer is inserted.  The
augmented version generated in a later step will introduce more tables and data
for additional complexity.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # A single table is enough for this basic version
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS tax_rate_components (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            percentage REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_base_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Only insert the rows that are strictly needed for the calculation.
    base_rows = [
        # category, year, percentage
        ("state and local income taxes after federal income tax effects", 2001, 3.0),
        ("state and local income taxes after federal income tax effects", 2002, 3.9),
        ("state and local income taxes after federal income tax effects", 2003, 2.2),
    ]

    cur.executemany(
        "INSERT INTO tax_rate_components (category, year, percentage) VALUES (?, ?, ?);",
        base_rows,
    )
    conn.commit()


def build_database(db_path: str):
    # Remove existing DB if present so the script is idempotent in local runs.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_base_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite database will be stored.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()