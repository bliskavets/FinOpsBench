import argparse
import sqlite3
from pathlib import Path

"""
This script generates a tiny synthetic SQLite database that will be used by
tools in the later steps.  Only the information required to answer the
question is stored, but it is structured so that it could easily be expanded
in subsequent steps.

Schema
------
securitization_stats
    metric TEXT         -- name of the metric (e.g. "cash_flows_on_retained_interests")
    year   INTEGER       -- fiscal year (e.g. 2013)
    amount_millions INTEGER -- amount expressed in millions

The primary-key is (metric, year).
"""

DEFAULT_DB_PATH = "synthetic_finance.db"


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS securitization_stats (
            metric TEXT NOT NULL,
            year   INTEGER NOT NULL,
            amount_millions INTEGER NOT NULL,
            PRIMARY KEY (metric, year)
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the minimal rows needed for the task."""
    data = [
        ("cash_flows_on_retained_interests", 2013, 249),
        ("cash_flows_on_retained_interests", 2012, 389),
        ("cash_flows_on_retained_interests", 2011, 569),
        # A few distracting rows that are *not* needed to answer the question
        ("total_assets_securitized", 2013, 35858),
        ("total_assets_securitized", 2012, 34055),
        ("total_assets_securitized", 2011, 40400),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO securitization_stats (metric, year, amount_millions) VALUES (?,?,?)",
        data,
    )
    conn.commit()


def build_database(output_path: str):
    # Ensure parent directory exists
    Path(output_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(output_path) as conn:
        create_schema(conn)
        populate_data(conn)
    print(f"Synthetic database created at {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for securitization stats.")
    parser.add_argument("--output", default=DEFAULT_DB_PATH, help="Path where the SQLite database will be stored")
    args = parser.parse_args()

    build_database(args.output)