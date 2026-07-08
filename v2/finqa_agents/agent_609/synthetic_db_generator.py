import argparse
import sqlite3
from pathlib import Path

"""
Synthetic DB Generator
----------------------
This script builds a **minimal** SQLite database that contains just enough
information to answer the question:
    "What is the percent change in effective tax rate from 2015 to 2016?"

The schema is intentionally simple at this stage.  We will augment it in a later
step to make the task harder, but for now we only add what is strictly
necessary so that the subsequent tools can retrieve the two GAAP effective tax
rates.

Current schema (v1):
    Table: financial_metrics
        year        INTEGER  -- fiscal year the metric relates to
        metric_name TEXT     -- name of the metric (e.g. 'Effective Tax Rate')
        value_type  TEXT     -- descriptor such as 'GAAP' or 'AsAdjusted'
        value       REAL     -- numeric value (percentage without the '%')

Primary Key is (year, metric_name, value_type) to ensure uniqueness.
"""

def create_schema(conn: sqlite3.Connection):
    """Create the database schema if it does not already exist."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_metrics (
            year INTEGER NOT NULL,
            metric_name TEXT NOT NULL,
            value_type TEXT NOT NULL,
            value REAL NOT NULL,
            PRIMARY KEY (year, metric_name, value_type)
        );
        """
    )
    conn.commit()


def populate_seed_data(conn: sqlite3.Connection):
    """Insert the seed rows required for the task."""
    seed_rows = [
        (2016, "Effective Tax Rate", "GAAP", 28.9),
        (2015, "Effective Tax Rate", "GAAP", 27.2),
        # Extra years or value types may be added here, but they are not
        # mandatory for the basic environment. Leaving them commented makes it
        # simple for now.
        # (2014, "Effective Tax Rate", "GAAP", 25.6),
    ]

    conn.executemany(
        """
        INSERT OR REPLACE INTO financial_metrics (year, metric_name, value_type, value)
        VALUES (?, ?, ?, ?);
        """,
        seed_rows,
    )
    conn.commit()


def generate_db(db_path: Path):
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        populate_seed_data(conn)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written",
    )
    args = parser.parse_args()

    generate_db(Path(args.output))