import argparse
import sqlite3
from pathlib import Path

"""
Synthetic Database Generator for the long-term debt scenario
===========================================================
This script creates a minimal SQLite database that contains exactly the
information required to answer the question:
    "What portion of the total long-term debt is due in the next 12 months?"

Schema
------
1. long_term_debt_maturities
   • id            INTEGER PRIMARY KEY AUTOINCREMENT
   • year_label    TEXT    — textual representation of the maturity bucket
   • amount_thousands INTEGER — amount (in thousands)

2. debt_summary
   • metric        TEXT PRIMARY KEY — descriptive metric name
   • amount_thousands INTEGER       — amount (in thousands)

The first table stores the schedule by year buckets, while the second table
stores the rolled-up figures that the note discloses (total scheduled and
current maturities).  Keeping them separate makes it straightforward to
perform different kinds of analyses in later, more complex environments.
"""

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Drop existing tables if we are re-running the generator
    cur.execute("DROP TABLE IF EXISTS long_term_debt_maturities;")
    cur.execute("DROP TABLE IF EXISTS debt_summary;")

    # Create tables
    cur.execute(
        """
        CREATE TABLE long_term_debt_maturities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_label TEXT NOT NULL,
            amount_thousands INTEGER NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE debt_summary (
            metric TEXT PRIMARY KEY,
            amount_thousands INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert maturity schedule (amounts are already expressed "in thousands")
    maturities = [
        ("2017", 27000),
        ("2018", 27000),
        ("2019", 63000),
        ("2020", 25000),
        ("2021", 86250),
        ("2022 and thereafter", 600000),
    ]
    cur.executemany(
        "INSERT INTO long_term_debt_maturities (year_label, amount_thousands) VALUES (?, ?);",
        maturities,
    )

    # Insert summary metrics
    summary_rows = [
        ("total_scheduled_maturities_of_long_term_debt", 828250),
        ("current_maturities_of_long_term_debt", 27000),
    ]
    cur.executemany(
        "INSERT INTO debt_summary (metric, amount_thousands) VALUES (?, ?);",
        summary_rows,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for long-term debt question")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite database file to create")
    args = parser.parse_args()

    # Ensure the parent directory exists
    db_path = Path(args.output).expanduser().resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Create / overwrite the database file
    conn = sqlite3.connect(str(db_path))
    try:
        create_tables(conn)
        populate_data(conn)
    finally:
        conn.close()

    print(f"Synthetic database successfully written to {db_path}")


if __name__ == "__main__":
    main()