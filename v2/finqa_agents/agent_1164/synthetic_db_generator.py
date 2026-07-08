import argparse
import sqlite3
import os

"""
This script generates a **minimal** synthetic sqlite database that contains the
information required to answer the question:
    "By how much did aircraft and facility financing renegotiations and
     rejections decrease from 2012 to 2013?"

The relevant information consists of two numeric values (amounts in millions of
USD) for two different fiscal years (2012 and 2013) for the single category
"aircraft and facility financing renegotiations and rejections".

Schema (initial version – will be extended in the augmented generator):
-----------------------------------------------------------------------
reorganization_items
    id          INTEGER PRIMARY KEY
    year        INTEGER  -- e.g. 2013, 2012
    category    TEXT     -- description of the item
    amount      REAL     -- amount in millions of USD, positive numbers

Only the rows needed for the calculation are inserted.  The augmented generator
will create a richer schema and many more rows to add complexity.
"""

CATEGORY_NAME = "aircraft and facility financing renegotiations and rejections"
DATA = [
    # year, amount (in millions)
    (2013, 320.0),
    (2012, 1951.0),
]

def create_database(db_path: str):
    # Remove existing file if any to create a fresh database each run
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE reorganization_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            amount REAL NOT NULL
        );
        """
    )

    # Insert required rows
    cur.executemany(
        "INSERT INTO reorganization_items (year, category, amount) VALUES (?, ?, ?);",
        [(year, CATEGORY_NAME, amount) for year, amount in DATA]
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output sqlite file")
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
