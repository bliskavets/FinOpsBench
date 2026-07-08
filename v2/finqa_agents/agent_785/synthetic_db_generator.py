import argparse
import sqlite3

# -------------------------------------------------------------
# synthetic_db_generator.py
# -------------------------------------------------------------
# This script creates a very small SQLite database that contains
# just enough information to answer the question:
# "what was the cumulative change in value for apple inc . between 2008 and 2013?"
#
# The database is intentionally minimal for the "non-augmented" version of
# the environment.  Only a single table (shareholder_return) is created,
# and only the rows strictly required for computing the answer are inserted.
# -------------------------------------------------------------

def build_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # One row per company per fiscal-year
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS shareholder_return (
            company TEXT NOT NULL,
            fiscal_year INTEGER NOT NULL,
            value INTEGER NOT NULL,
            PRIMARY KEY (company, fiscal_year)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert only the data directly relevant to answering the question."""
    cur = conn.cursor()

    apple_data = [
        ("Apple Inc.", 2008, 100),
        ("Apple Inc.", 2009, 163),
        ("Apple Inc.", 2010, 250),
        ("Apple Inc.", 2011, 335),
        ("Apple Inc.", 2012, 589),
        ("Apple Inc.", 2013, 431),
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO shareholder_return (company, fiscal_year, value) VALUES (?, ?, ?);",
        apple_data,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic finance database with minimal data needed to answer the Apple cumulative change question."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)

    try:
        build_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
