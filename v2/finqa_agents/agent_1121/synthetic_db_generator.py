import argparse
import sqlite3

"""
This script creates a minimal synthetic SQLite database that models the part of the
financial statement necessary to answer the question:
    "What was the growth rate of maturities from 2008 to 2009?"

The schema is intentionally simple – a single table holding yearly maturity
figures – yet it is realistic enough for tool-based reasoning.  More tables and
complexity will be added in the augmented version.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # One table capturing the scheduled maturities per year (in thousands USD)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS debt_maturities (
            year INTEGER PRIMARY KEY,
            amount INTEGER  -- stored in whole dollars, already multiplied out
        );
        """
    )
    conn.commit()

def seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Data taken from the original scenario's table (amounts already stripped of
    # formatting characters and converted to integers).
    data = [
        (2008, 193_101),
        (2009, 605_762),
        (2010, 282_138),
        (2011, 303_191),
        (2012, 527_221),
    ]
    cur.executemany("INSERT OR REPLACE INTO debt_maturities(year, amount) VALUES (?, ?);", data)
    conn.commit()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()

if __name__ == "__main__":
    main()
