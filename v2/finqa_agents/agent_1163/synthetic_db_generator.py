import argparse
import sqlite3
from pathlib import Path


"""
synthetic_db_generator.py
========================
Creates a lightweight SQLite database that contains just enough
information to answer the question:

    "What was the percentage change in the asset management revenue from
    2008 to 2009?"

Database layout
---------------
Table: financial_metrics
    year        INTEGER  -- calendar year of the figure (e.g., 2009)
    metric      TEXT     -- e.g., "asset_management_revenue"
    amount_mil  REAL     -- amount expressed **in millions** of dollars

Only the rows that are strictly necessary for the task are inserted, but
more rows can easily be added later if future tasks need them.
"""

DEFAULT_DB_NAME = "synthetic_finance.db"

def build_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_metrics (
            year        INTEGER NOT NULL,
            metric      TEXT    NOT NULL,
            amount_mil  REAL    NOT NULL,
            PRIMARY KEY (year, metric)
        );
        """
    )
    conn.commit()


def populate_core_data(conn: sqlite3.Connection) -> None:
    """Insert the core datapoints required to compute the answer."""
    rows = [
        (2008, "asset_management_revenue", 686.0),  # $686 million in 2008
        (2009, "asset_management_revenue", 858.0),  # $858 million in 2009
    ]
    conn.executemany(
        "INSERT OR REPLACE INTO financial_metrics (year, metric, amount_mil) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_NAME,
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    # (Re)create the database
    conn = sqlite3.connect(args.output)
    try:
        build_schema(conn)
        populate_core_data(conn)
        print(f"Synthetic database created at {args.output}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
