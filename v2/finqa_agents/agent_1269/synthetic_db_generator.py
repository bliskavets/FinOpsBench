import argparse
import os
import sqlite3

"""Synthetic database generator for the market-risk scenario.

For the current task the agent ultimately needs to compute the average
interest income for fiscal years 2017 and 2018.  All the information
required for that calculation can be represented in a single table that
stores annual interest-income figures (amounts are in millions of USD).

Schema
======
interest_income
----------------
year     INTEGER  PRIMARY KEY
amount   REAL     -- interest income for that fiscal year (in millions)
"""

DEFAULT_DB_PATH = "synthetic_finance.db"


def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema that is necessary for the task."""
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS interest_income (
            year   INTEGER PRIMARY KEY,
            amount REAL NOT NULL        -- stored in millions
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic rows that model the factual numbers.

    Figures are taken from the narrative (but *not* exposed to an agent)
    so that the downstream tools can retrieve them and make the proper
    calculation.
    """
    cur = conn.cursor()
    # Clear any existing rows to make the script idempotent.
    cur.execute("DELETE FROM interest_income;")

    rows = [
        (2017, 19.4),  # 2017 interest income in millions (USD)
        (2018, 21.8),  # 2018 interest income in millions (USD)
    ]
    cur.executemany("INSERT INTO interest_income (year, amount) VALUES (?, ?);", rows)
    conn.commit()


def generate_database(output_path: str = DEFAULT_DB_PATH):
    # Remove the old DB if it exists so that reruns start cleanly.
    if os.path.exists(output_path):
        os.remove(output_path)

    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create the synthetic finance database needed for the environment.")
    parser.add_argument("--output", default=DEFAULT_DB_PATH, help="Path where the SQLite DB should be saved.")
    args = parser.parse_args()

    generate_database(args.output)
    print(f"Synthetic finance database successfully written to {args.output}")