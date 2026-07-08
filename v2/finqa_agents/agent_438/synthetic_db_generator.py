import argparse
import os
import sqlite3

# -----------------------------------------------------------------------------
# Synthetic DB Generator (initial, non-augmented version)
# -----------------------------------------------------------------------------
# This script creates a very small SQLite database that contains exactly the
# information required to answer the question:
#     "what value of debt in thousands will mature between 2009 and 2011?"
# The information is stored in a single table called `debt_maturities` with the
# following schema:
#     year   INTEGER  PRIMARY KEY
#     amount INTEGER  -- amount in thousands of dollars
# -----------------------------------------------------------------------------

def create_connection(db_path: str):
    """Create a database connection to the SQLite database specified by db_path."""
    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path)
    return conn


def init_schema(conn: sqlite3.Connection):
    """Create the required table in the database."""
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS debt_maturities (
            year   INTEGER PRIMARY KEY,
            amount INTEGER NOT NULL  -- stored in thousands
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic data that mirrors the figures from the scenario."""
    cursor = conn.cursor()

    # Clear the table first in case we are re-running the generator
    cursor.execute("DELETE FROM debt_maturities")

    data = [
        (2009, 516_019),
        (2010, 763_036),
        (2011, 897_367),
        (2012, 3_625_459),
        (2013, 579_461),
    ]

    cursor.executemany("INSERT INTO debt_maturities(year, amount) VALUES(?, ?)", data)
    conn.commit()


def build_database(db_path: str):
    conn = create_connection(db_path)
    try:
        init_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for debt maturities example")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic database successfully created at {args.output}")


if __name__ == "__main__":
    main()
