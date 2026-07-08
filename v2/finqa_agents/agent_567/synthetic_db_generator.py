import argparse
import sqlite3
import os

"""
synthetic_db_generator.py

Creates a lightweight SQLite database that contains only the information
required to answer the question:
    "what is the short-term debt as a percent of total debt , in 2019?"

Schema
------
Table: debt_summary
    id INTEGER PRIMARY KEY AUTOINCREMENT
    year INTEGER                      -- fiscal year of the entry
    category TEXT                     -- e.g. "short-term borrowings", "total debt"
    amount REAL                       -- monetary amount in millions USD

Only the rows that are necessary for computing the requested ratio are
inserted, plus a few extra rows that might be useful later.  All numeric
values are taken directly from the scenario description.

The script takes a single argument:
    --output  Path where the SQLite database should be created.  If the file
              already exists it will be overwritten.
"""

def build_database(path: str):
    # Overwrite existing database, if any
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE debt_summary (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            year     INTEGER NOT NULL,
            category TEXT    NOT NULL,
            amount   REAL    NOT NULL
        );
        """
    )

    # Insert relevant rows (values are in millions USD as per scenario)
    rows = [
        # 2019
        (2019, "short-term borrowings", 58.2),
        (2019, "current portion of long-term debt", 40.4),
        (2019, "long-term debt", 2907.3),
        (2019, "long-term debt 2013 related party", 320.1),
        (2019, "total debt", 3326.0),
        # 2018
        (2018, "short-term borrowings", 54.3),
        (2018, "current portion of long-term debt", 406.6),
        (2018, "long-term debt", 2967.4),
        (2018, "long-term debt 2013 related party", 384.3),
        (2018, "total debt", 3812.6),
    ]

    cur.executemany(
        "INSERT INTO debt_summary (year, category, amount) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite database will be stored.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
