import argparse
import sqlite3
import os

"""
This script creates a **minimal** SQLite database that contains all numerical
information required to answer the question:
    "What is the percentage change in the average total short-duration
     advances from 2013 to 2014?"

To keep things simple we model a single table `short_duration_advances` with:
    year                       INTEGER  -- calendar year
    avg_total_advances_mil     REAL     -- average total short-duration advances
                                         expressed in millions of USD

Only three rows (2012-2014) are inserted, mirroring the snippet that appears
in the original scenario.  Extra columns / rows may be added later when we
augment the environment.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS short_duration_advances (
            year INTEGER PRIMARY KEY,
            avg_total_advances_mil REAL
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    data = [
        (2012, 3365.0),
        (2013, 3749.0),
        (2014, 3867.0),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO short_duration_advances(year, avg_total_advances_mil) VALUES (?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be created/overwritten",
    )
    args = parser.parse_args()

    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    # Overwrite any existing file
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
