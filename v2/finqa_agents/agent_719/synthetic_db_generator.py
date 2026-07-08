import argparse
import sqlite3
import os

"""
This script builds a tiny SQLite database that contains just enough
information to answer the question:
    "What is the highest dividend yield during 2016-2018?"

Schema (very small for the initial environment):
------------------------------------------------
metrics (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    year          INTEGER NOT NULL,                 -- e.g. 2018
    metric_name   TEXT    NOT NULL,                 -- e.g. "dividend_yield"
    value         REAL    NOT NULL                  -- stored as a simple float
)

Only the rows strictly necessary for solving the task are inserted, but the
schema is generic enough for potential re-use.
"""

def build_database(db_path: str):
    # Remove any existing database to guarantee idempotency of the generator.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE metrics (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            year        INTEGER NOT NULL,
            metric_name TEXT    NOT NULL,
            value       REAL    NOT NULL
        );
        """
    )

    # Insert the key dividend-yield figures for the three relevant years
    data = [
        (2016, "dividend_yield", 3.634),
        (2017, "dividend_yield", 3.573),
        (2018, "dividend_yield", 3.884),
    ]
    cur.executemany("INSERT INTO metrics (year, metric_name, value) VALUES (?, ?, ?);", data)

    # Commit and close
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for highest dividend-yield task.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written.")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
