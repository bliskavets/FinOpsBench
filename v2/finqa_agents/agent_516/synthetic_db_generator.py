import argparse
import sqlite3
from pathlib import Path


"""
This script builds a *minimal* synthetic SQLite database reproducing just enough of
ACE Limited's credit-facility information required to answer the question:

    "What portion of the total credit-line limits is from the syndicated letter of
    credit facility?"

Schema
------
credit_facilities
    id              INTEGER PRIMARY KEY
    facility_name   TEXT              -- descriptive name of the credit facility
    credit_limit    REAL              -- the credit-line limit (in millions of USD)
    usage           REAL              -- amount utilised (in millions of USD)
    expiry_date     TEXT              -- textual representation of the expiry

Only four actual facilities are inserted.  The overall "total" row that appears
in the narrative is *not* stored; it can be derived by summing `credit_limit`.
All monetary figures mirror the values in the narrative.
"""

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS credit_facilities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            facility_name TEXT NOT NULL,
            credit_limit REAL NOT NULL,
            usage REAL NOT NULL,
            expiry_date TEXT NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    rows = [
        (
            "Syndicated Letter of Credit Facility",
            1000.0,
            574.0,
            "Nov. 2012",
        ),
        (
            "Revolving Credit/LOC Facility",
            500.0,
            370.0,
            "Nov. 2012",
        ),
        (
            "Bilateral Letter of Credit Facility",
            500.0,
            500.0,
            "Sept. 2014",
        ),
        (
            "Funds at Lloyds Capital Facilities",
            400.0,
            340.0,
            "Dec. 2015",
        ),
    ]

    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO credit_facilities (facility_name, credit_limit, usage, expiry_date)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )
    conn.commit()


def build_database(db_path: Path) -> None:
    if db_path.exists():
        db_path.unlink()  # start fresh every time
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for credit-facility example.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created.")
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
