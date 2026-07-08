import argparse
import os
import sqlite3

"""
This script builds a very small SQLite database that will later be queried via tools.  
Only the information strictly required to answer the question is inserted here;  
more complexity / noise will be added in the *augmented* version of the generator.

Schema
------
Table: retirement_obligations
    id                    INTEGER PRIMARY KEY AUTOINCREMENT
    fiscal_year           INTEGER              -- e.g. 2002, 2003
    obligation_millions   INTEGER              -- value at 31-Dec of that year (in millions)
"""

def build_database(db_path: str):
    # Remove the database if it already exists so that repeated runs start cleanly
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE retirement_obligations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,
            obligation_millions INTEGER NOT NULL
        );
        """
    )

    # Insert the values needed for the task
    rows = [
        (2002, 339),  # obligation as of 31-Dec-2002
        (2003, 390)   # obligation as of 31-Dec-2003
    ]
    cur.executemany(
        "INSERT INTO retirement_obligations (fiscal_year, obligation_millions) VALUES (?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for the task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
