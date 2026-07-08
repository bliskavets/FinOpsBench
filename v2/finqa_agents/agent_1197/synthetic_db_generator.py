import argparse
import os
import sqlite3

# This script generates a very small synthetic database that contains exactly the
# information needed to answer the question:
# "how many years of tax examination is the company subject to in mississippi?"
#
# The idea is to encode the markdown table from the scenario as a relational
# table that stores, for every jurisdiction, the first open tax year and the
# last open tax year (inclusive).  The agent will later need to retrieve the
# two years for Mississippi and take the difference.

def create_connection(db_path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    return sqlite3.connect(db_path)


def build_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # One simple table is sufficient for the current step.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS tax_examinations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            jurisdiction TEXT NOT NULL,
            first_open_year INTEGER NOT NULL,
            last_open_year INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Data extracted from the markdown table in the scenario description.
    data = [
        ("california", 2007, 2012),
        ("louisiana", 2007, 2012),
        ("mississippi", 2009, 2012),
        ("virginia", 2006, 2012),
    ]

    cur.executemany(
        """INSERT INTO tax_examinations (jurisdiction, first_open_year, last_open_year)
        VALUES (?, ?, ?);""",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite DB file to create.")
    args = parser.parse_args()

    # Remove the DB if it already exists to start fresh.
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = create_connection(args.output)
    build_schema(conn)
    populate_data(conn)
    conn.close()


if __name__ == "__main__":
    main()
