import argparse
import sqlite3

"""
synthetic_db_generator.py

Creates a minimal SQLite database containing the information
required to answer the question:
"What percentage of total maturities of debt come due after 2019?"

Schema:
    debt_maturities(
        year TEXT PRIMARY KEY,   -- e.g. "2015", "thereafter", "total"
        amount INTEGER          -- amount in millions
    )

The script inserts the numbers that appear in the scenario.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS debt_maturities (
            year TEXT PRIMARY KEY,
            amount INTEGER
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic rows needed for the task."""
    data = {
        "2015": 2717,
        "2016": 1684,
        "2017": 3059,
        "2018": 2328,
        "2019": 2819,
        "thereafter": 28422,
        "total": 41029,
    }
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO debt_maturities(year, amount) VALUES(?, ?);",
        data.items(),
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database to create.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()