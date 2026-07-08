import argparse
import sqlite3
import os

"""
This script generates a small SQLite database that models the dividend information
contained in the scenario.  Only the data needed to solve the question is
inserted at this stage.

Schema:
    dividends(
        year INTEGER PRIMARY KEY,
        declared REAL,   -- total dividends declared (in millions USD)
        paid     REAL    -- total dividends actually paid (in millions USD)
    )

Content:
    2002 -> declared 262, paid 257
    2003 -> declared 300, paid 291
    2004 -> declared 331, paid 325

Running the file:
    python synthetic_db_generator.py --output synthetic_finance.db

If the file already exists it will be overwritten.
"""

def create_database(db_path: str):
    # Remove existing database if present to make the script idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE dividends (
            year INTEGER PRIMARY KEY,
            declared REAL NOT NULL,
            paid REAL NOT NULL
        );
        """
    )

    # Insert the three rows we know from the scenario
    dividend_rows = [
        (2002, 262.0, 257.0),
        (2003, 300.0, 291.0),
        (2004, 331.0, 325.0),
    ]
    cur.executemany(
        "INSERT INTO dividends(year, declared, paid) VALUES(?, ?, ?);",
        dividend_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite database will be stored.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
