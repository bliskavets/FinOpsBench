import argparse
import sqlite3
import os

"""
synthetic_db_generator.py

This script creates a minimal SQLite database that contains exactly the data
required to answer the question:

    "In December 2012 what was the percentage difference in the carrying values
     of the long-term debt excluding current portion?"

The database is intentionally kept small for the *initial* environment.  It will
be made richer and more deceptive in the augmented version later on.

Schema
------
Table: long_term_debt
    year            INTEGER PRIMARY KEY
    carrying_value  REAL    -- value expressed in millions USD
    fair_value      REAL    -- corresponding fair value

Only two records are inserted (for 2011 and 2012).
"""

def create_connection(db_path: str):
    """Create a SQLite connection (and file if it does not exist)."""
    # Ensure the directory exists
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    return sqlite3.connect(db_path)


def init_schema(con: sqlite3.Connection):
    cur = con.cursor()
    # Drop the table if it exists so the script is idempotent
    cur.execute("DROP TABLE IF EXISTS long_term_debt;")
    cur.execute(
        """
        CREATE TABLE long_term_debt (
            year            INTEGER PRIMARY KEY,
            carrying_value  REAL NOT NULL,
            fair_value      REAL NOT NULL
        );
        """
    )
    con.commit()


def populate_data(con: sqlite3.Connection):
    cur = con.cursor()
    # Data sourced from the scenario description (values in millions USD)
    data = [
        (2011, 4484.0, 5002.0),  # December 31 2011 figures
        (2012, 4916.0, 5363.0),  # December 31 2012 figures
    ]
    cur.executemany(
        "INSERT INTO long_term_debt (year, carrying_value, fair_value) VALUES (?, ?, ?);",
        data,
    )
    con.commit()


def main(db_output_path: str):
    con = create_connection(db_output_path)
    try:
        init_schema(con)
        populate_data(con)
    finally:
        con.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    main(args.output)
