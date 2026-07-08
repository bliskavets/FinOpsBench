import argparse
import sqlite3

# -------------------------------------------------------------
# Synthetic Database Generator (basic version)
# -------------------------------------------------------------
# This script builds a minimal sqlite database that contains all
# information required to answer the question "how much did the
# company’s valuation allowance decrease from 2011 to 2012?".
#
# Table design (basic version):
#   valuation_allowance(year INTEGER PRIMARY KEY, balance INTEGER)
#
# The balances are taken directly from the scenario description
# provided in the task statement.
# -------------------------------------------------------------

def create_connection(db_path: str):
    """Create a database connection to a SQLite database."""
    conn = sqlite3.connect(db_path)
    return conn


def init_schema(conn: sqlite3.Connection):
    """Create tables required for the basic environment."""
    cur = conn.cursor()
    # Drop if exists to allow re-generation
    cur.execute("DROP TABLE IF EXISTS valuation_allowance")
    cur.execute(
        """
        CREATE TABLE valuation_allowance (
            year INTEGER PRIMARY KEY,
            balance INTEGER -- balance at December 31 of the given year (USD thousands)
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic data derived from the scenario text."""
    data = [
        (2010, 23788),  # balance at 31 Dec 2010
        (2011, 21579),  # balance at 31 Dec 2011
        (2012, 19520),  # balance at 31 Dec 2012
    ]
    conn.executemany("INSERT INTO valuation_allowance (year, balance) VALUES (?, ?)", data)
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for valuation allowance example")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output SQLite DB file")
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        init_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
