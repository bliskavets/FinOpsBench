import argparse
import sqlite3
import os
from typing import List, Tuple

"""
This script generates a synthetic SQLite database that is sufficient to answer the
question: "what is the percentage change in the r&d expenses from 2015 to 2016?"

The database is intentionally **minimal** at this stage.  It only stores the R&D
expenditures for the years that are relevant (plus a couple of extra years so
that the table does not look too artificial).  In later steps we will augment
this to make the environment harder.
"""

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Drop if exists for idempotency during repeated runs
    cur.execute("DROP TABLE IF EXISTS rd_expenses;")

    cur.execute(
        """
        CREATE TABLE rd_expenses (
            year INTEGER PRIMARY KEY,
            amount_million REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Values are taken from the scenario description.
    data: List[Tuple[int, float]] = [
        (2014, 190.0),  # an irrelevant extra year
        (2015, 191.0),
        (2016, 189.0),
        (2017, 201.0),
    ]
    cur.executemany("INSERT INTO rd_expenses (year, amount_million) VALUES (?, ?);", data)
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for R&D expense question.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created (overwritten if exists).",
    )
    args = parser.parse_args()

    # Remove existing DB if any so that the script is deterministic
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_tables(conn)
        populate_tables(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
