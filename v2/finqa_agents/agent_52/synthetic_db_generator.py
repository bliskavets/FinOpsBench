import argparse
import sqlite3
import os

"""
This script creates a minimal SQLite database that contains exactly the
information needed to answer the question:
"What was the percentage change in the number of RSUs outstanding from 2012 to 2013?"

Schema:
    rsu_nonvested (
        year INTEGER PRIMARY KEY,
        count_thousands INTEGER   -- number of non-vested RSUs at year-end (in thousands)
    )

Two rows are inserted for 2012 and 2013 based on the scenario description.
"""

def build_database(db_path: str):
    # Remove existing database if any to enable re-running the generator
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE rsu_nonvested (
            year INTEGER PRIMARY KEY,
            count_thousands INTEGER NOT NULL
        );
        """
    )

    # Insert synthetic data derived from the scenario
    data = [
        (2012, 4822),  # Non-vested RSUs at December 31, 2012 (in thousands)
        (2013, 3859),  # Non-vested RSUs at December 31, 2013 (in thousands)
    ]
    cur.executemany("INSERT INTO rsu_nonvested (year, count_thousands) VALUES (?, ?);", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database for RSU question.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
