import argparse
import os
import sqlite3
from datetime import datetime

"""
This script builds a *minimal* synthetic finance database that contains just the
information required to answer the question regarding the percentage of
processing fees & expenses for the May-2004 refinancing.

Schema (v1 – non-augmented):
--------------------------------------------------------------
loan_facilities
    id                                INTEGER PRIMARY KEY
    facility_name                     TEXT          -- human readable label
    closing_date                      TEXT          -- ISO-8601 date string
    net_proceeds_million              REAL          -- net proceeds received ($M)
    amount_repaid_prev_facility_million REAL        -- portion used to repay previous facility ($M)

Only one record is inserted – the May-2004 senior secured credit facility that
is referenced in the scenario text.
"""

def create_schema(conn: sqlite3.Connection):
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS loan_facilities (
            id INTEGER PRIMARY KEY,
            facility_name TEXT NOT NULL,
            closing_date TEXT NOT NULL,
            net_proceeds_million REAL NOT NULL,
            amount_repaid_prev_facility_million REAL NOT NULL
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Insert the single record we need for the base environment."""
    # Remove any existing rows to make the script idempotent when re-run.
    conn.execute("DELETE FROM loan_facilities;")

    conn.execute(
        """
        INSERT INTO loan_facilities (
            facility_name,
            closing_date,
            net_proceeds_million,
            amount_repaid_prev_facility_million
        ) VALUES (?, ?, ?, ?);
        """,
        (
            "Senior Secured Credit Facility (May 2004)",
            "2004-05-25",  # an arbitrary date in May 2004
            685.5,
            670.0,
        ),
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved")
    args = parser.parse_args()

    # Ensure parent directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    # Create / overwrite database
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()