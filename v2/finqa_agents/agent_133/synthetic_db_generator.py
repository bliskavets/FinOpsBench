import argparse
import sqlite3
import os

"""
This script creates a minimal SQLite database that contains the data
needed to compute the growth rate in statutory capital and surplus for
the property and casualty insurance subsidiaries between 2011 and 2012.

Schema
------
statutory_surplus
    id              INTEGER PRIMARY KEY
    subsidiary_type TEXT            -- e.g. "property_and_casualty", "us_life", etc.
    year            INTEGER         -- calendar year
    amount_millions REAL            -- statutory capital & surplus amount in USD millions

Only the rows required for the current question are inserted, but the
schema is flexible enough for future expansion in the augmented
version.
"""

def create_database(path: str):
    # Remove existing DB if any (helps when re-running the generator)
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create schema
    cur.execute("""
        CREATE TABLE statutory_surplus (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subsidiary_type TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount_millions REAL NOT NULL
        )
    """)

    # Insert the two necessary rows for the question
    surplus_rows = [
        ("property_and_casualty", 2011, 7412.0),
        ("property_and_casualty", 2012, 7645.0)
    ]
    cur.executemany(
        "INSERT INTO statutory_surplus (subsidiary_type, year, amount_millions) VALUES (?, ?, ?)",
        surplus_rows,
    )

    conn.commit()
    conn.close()
    print(f"Synthetic database created at {path}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved")
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
