#!/usr/bin/env python
"""
synthetic_db_generator.py

This script generates a small SQLite database that contains the minimal
information required to answer the question:
    "What is the average number of shares per registered holder as of
    February 19, 2016?"

The database contains one table:
    daily_shareholder_info
        - snapshot_date        TEXT  (ISO‐8601 YYYY-MM-DD)
        - outstanding_shares   INTEGER
        - registered_holders   INTEGER

Only a single row (the one relevant for 2016-02-19) is inserted.  Extra rows
and extra tables will be added later in the *augmented* version of this
script.

Usage
-----
python synthetic_db_generator.py --output synthetic_finance.db
"""
from __future__ import annotations
import argparse
import sqlite3
from pathlib import Path

def build_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    # Create the table that stores the shareholder snapshot information.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS daily_shareholder_info (
            snapshot_date TEXT PRIMARY KEY,
            outstanding_shares INTEGER NOT NULL,
            registered_holders INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    # Insert the snapshot for 2016-02-19.  Numbers taken from the scenario.
    cur.execute(
        """
        INSERT OR REPLACE INTO daily_shareholder_info
            (snapshot_date, outstanding_shares, registered_holders)
        VALUES
            ('2016-02-19', 423897556, 159)
        ;
        """
    )
    conn.commit()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database that will be created/overwritten.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists.
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Create/connect to the SQLite DB file.
    conn = sqlite3.connect(db_path)
    try:
        build_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
