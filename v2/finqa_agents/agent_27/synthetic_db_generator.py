import argparse
import sqlite3
import os

"""
synthetic_db_generator.py
------------------------
This script creates a **very small** SQLite database that contains only the
information required to answer the question:
    "What was the difference in operating profit margins *as adjusted* from
    2015 to 2016?"

A single table called `financial_metrics` is created.  It stores financial
metric values by year.  For the purposes of the minimal (non-augmented)
environment we only insert the *operating profit margin (adjusted)* for 2015,
2016 and 2017.  Additional years / metrics will be added in the augmented
version created later in the pipeline.

Table: financial_metrics
    id              INTEGER PRIMARY KEY AUTOINCREMENT
    year            INTEGER            -- calendar year of the metric
    metric_name     TEXT               -- e.g. "operating_profit_margin_adj"
    value           REAL               -- numeric value of the metric (e.g. 14.6)
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            metric_name TEXT NOT NULL,
            value REAL NOT NULL
        )
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Insert only the rows we need for the initial (simple) environment."""
    rows = [
        (2015, "operating_profit_margin_adj", 13.0),
        (2016, "operating_profit_margin_adj", 14.6),
        (2017, "operating_profit_margin_adj", 15.3),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO financial_metrics (year, metric_name, value) VALUES (?, ?, ?)",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite database should be created.",
    )
    args = parser.parse_args()

    # Remove existing DB to ensure idempotency when re-running.
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)

    create_schema(conn)
    seed_data(conn)

    conn.close()
    print(f"Synthetic database created at: {args.output}")


if __name__ == "__main__":
    main()