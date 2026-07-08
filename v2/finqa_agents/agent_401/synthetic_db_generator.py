import argparse
import os
import sqlite3

"""
Synthetic database generator for the finance scenario.
Creates a minimal SQLite database with the metrics that are required
for answering the question:
    "in 2008 what was the ratio of the north american net favorable prior period development to the catastrophe losses"

We purposefully add a handful of extra rows/metrics so that a future agent
cannot rely on naive queries such as `SELECT value FROM metrics` without
proper filtering.  Nevertheless, only a single table is strictly needed
at this basic stage.
"""


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            business_unit TEXT NOT NULL,
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,          -- e.g. 'catastrophe_losses', 'prior_period_development'
            value_million REAL NOT NULL    -- monetary value expressed in millions USD
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    data = [
        # Core rows needed to compute the answer
        ("Insurance North American", 2008, "catastrophe_losses", 298.0),
        ("Insurance North American", 2008, "prior_period_development", 351.0),
        # Additional data (noise)
        ("Insurance North American", 2007, "catastrophe_losses", 16.0),
        ("Insurance North American", 2007, "prior_period_development", -9.0),
        ("Insurance North American", 2006, "catastrophe_losses", 0.0),
        ("Insurance North American", 2006, "prior_period_development", -65.0),
        ("ACE USA", 2008, "catastrophe_losses", 40.0),
        ("ACE USA", 2008, "prior_period_development", 12.0),
        ("ACE Bermuda", 2008, "catastrophe_losses", 55.0),
        ("ACE Bermuda", 2008, "prior_period_development", 5.0),
    ]
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO financial_metrics (business_unit, year, metric, value_million)
        VALUES (?, ?, ?, ?);
        """,
        data,
    )
    conn.commit()


def generate_database(db_path: str):
    # Remove existing DB to ensure a clean regeneration
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB should be stored.")
    args = parser.parse_args()

    generate_database(args.output)


if __name__ == "__main__":
    main()
