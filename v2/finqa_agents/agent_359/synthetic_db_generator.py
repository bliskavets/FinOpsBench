import argparse
import sqlite3
from datetime import date

"""
Synthetic DB Generator (baseline version)
----------------------------------------
Creates a very small SQLite database that models only the data
strictly needed to answer the baseline question:

    "What is the yearly interest expense related to the 3.25% note
    issued in January 2016, in millions?"

The database contains one table – debt_notes – which holds basic
characteristics of each note that was issued in January 2016.
We populate it with *two* notes exactly mirroring the narrative in the
scenario text so that the correct answer can be derived from the data
itself (principal × coupon rate).

Schema (debt_notes)
-------------------
id                INTEGER  primary key
issuance_date     TEXT     ISO-formatted date when note was issued
principal_million REAL     Principal amount expressed in millions USD
coupon_rate_pct   REAL     Coupon rate in percentage points (e.g. 3.25)
term_years        INTEGER  Contractual tenor of the note in years
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS debt_notes (
            id INTEGER PRIMARY KEY,
            issuance_date TEXT NOT NULL,
            principal_million REAL NOT NULL,
            coupon_rate_pct REAL NOT NULL,
            term_years INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_seed_data(conn: sqlite3.Connection):
    """Insert the two notes described in the scenario text."""
    notes = [
        # id, issuance_date, principal_million, coupon_rate_pct, term_years
        (1, "2016-01-15", 400.0, 2.00, 3),  # 3-year note, 2.00%
        (2, "2016-01-15", 400.0, 3.25, 7),  # 7-year note, 3.25%
    ]
    conn.executemany(
        "INSERT INTO debt_notes (id, issuance_date, principal_million, coupon_rate_pct, term_years) "
        "VALUES (?, ?, ?, ?, ?);",
        notes,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for baseline environment")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where SQLite DB will be created")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
