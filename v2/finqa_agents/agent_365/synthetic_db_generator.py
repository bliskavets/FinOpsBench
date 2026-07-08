import argparse
import sqlite3
import os

"""
This script creates a lightweight SQLite database that contains the
minimum information required to answer the question:
"What is the decrease observed in the future minimum rental payments during 2008 and 2009?"

Schema (v1 – non-augmented):
----------------------------------------------------------
Table: future_min_rental_payments
    year INTEGER PRIMARY KEY,
    amount_millions INTEGER  -- payment amount in millions of USD

Only the rows that are strictly necessary for the computation are stored.
"""

def create_connection(db_file):
    # Remove existing db file if it exists to enable deterministic regeneration
    if os.path.exists(db_file):
        os.remove(db_file)
    conn = sqlite3.connect(db_file)
    return conn

def create_schema(conn):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE future_min_rental_payments (
            year INTEGER PRIMARY KEY,
            amount_millions INTEGER NOT NULL
        );
        """
    )
    conn.commit()

def populate_data(conn):
    data_rows = [
        (2008, 317),
        (2009, 275),
        # The following rows are not required for the base answer but are kept
        # for completeness and to make the schema realistic.
        (2010, 236),
        (2011, 214),
        (2012, 191)
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO future_min_rental_payments (year, amount_millions) VALUES (?, ?);",
        data_rows,
    )
    conn.commit()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite DB file")
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()

if __name__ == "__main__":
    main()
