import argparse
import os
import sqlite3
from typing import List, Tuple

# -----------------------------------------------------------------------------
# Synthetic DB Generator for the financial scenario
# -----------------------------------------------------------------------------
# This script creates a local SQLite database that contains the minimum amount
# of data required to answer the question:
#   "what are total african net undeveloped acres in thousands for 12/31/15?"
#
# The database is intentionally kept simple for the initial environment.  Later
# (in the augmented version) the schema will be made more complex.
# -----------------------------------------------------------------------------

def get_rows() -> List[Tuple[str, int, int]]:
    """Return hard-coded rows (region, year, acres_in_thousands)."""
    # Data is taken from the markdown table in the scenario description.
    data = [
        ("u.s.", 2015, 211),
        ("e.g.", 2015, 36),
        ("other africa", 2015, 1950),
        ("total africa", 2015, 1986),
        ("other international", 2015, 88),

        ("u.s.", 2016, 150),
        ("e.g.", 2016, 2014),
        ("other africa", 2016, 1502),
        ("total africa", 2016, 1502),
        ("other international", 2016, 2014),

        ("u.s.", 2017, 94),
        ("e.g.", 2017, 2014),
        ("other africa", 2017, 1089),
        ("total africa", 2017, 1089),
        ("other international", 2017, 2014),
    ]
    return data


def initialise_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS net_undeveloped_acreage (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            region          TEXT NOT NULL,
            year            INTEGER NOT NULL,
            acres_thousand  INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection, rows: List[Tuple[str, int, int]]):
    cur = conn.cursor()
    cur.executemany(
        """INSERT INTO net_undeveloped_acreage (region, year, acres_thousand)
               VALUES (?, ?, ?);""",
        rows,
    )
    conn.commit()


def build_database(db_path: str):
    # Remove old file if it exists to start fresh
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    try:
        initialise_schema(conn)
        populate_data(conn, get_rows())
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Synthetic DB generator")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path of the sqlite database to generate",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()