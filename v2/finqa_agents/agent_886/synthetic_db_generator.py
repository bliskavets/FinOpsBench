import argparse
import sqlite3
import os

"""
Synthetic Database Generator (Initial Version)
---------------------------------------------
This script creates a minimal SQLite database that contains only the information
strictly necessary to answer the question:
    "What was the average capital expenditures, in millions, for 2016 and 2015?"

Schema
------
capital_expenditures
    year            INTEGER PRIMARY KEY
    amount_million  INTEGER            -- capital expenditure for the year (in millions)

The table is populated with a concise set of records, including the two years we
care about (2015 and 2016) plus an extra neighbouring year (2017) to keep the
dataset realistic while still simple.

Running the script
------------------
python synthetic_db_generator.py --output synthetic_finance.db
"""

def create_connection(db_path: str):
    # Remove existing db if any to allow regeneration
    if os.path.exists(db_path):
        os.remove(db_path)
    return sqlite3.connect(db_path)

def create_tables(conn: sqlite3.Connection):
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE capital_expenditures (
            year            INTEGER PRIMARY KEY,
            amount_million  INTEGER NOT NULL
        );
        """
    )
    conn.commit()

def seed_data(conn: sqlite3.Connection):
    cursor = conn.cursor()
    # Seed with the relevant numbers extracted from the scenario description
    data = [
        (2015, 90),
        (2016, 64),
        (2017, 81),  # extra year (not required but makes the DB more plausible)
    ]
    cursor.executemany(
        "INSERT INTO capital_expenditures (year, amount_million) VALUES (?, ?);",
        data,
    )
    conn.commit()

def main():
    parser = argparse.ArgumentParser(description="Synthetic Finance DB Generator (Initial)")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output SQLite DB file")
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_tables(conn)
        seed_data(conn)
    finally:
        conn.close()

if __name__ == "__main__":
    main()
