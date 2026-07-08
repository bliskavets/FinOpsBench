#!/usr/bin/env python3
"""
synthetic_db_generator.py – Step 2
=================================
Creates the *minimal* SQLite schema required to answer the question:
    "How many total stock options were granted in 2014 and 2015 combined?"

Database design (minimal version)
---------------------------------
Table: stock_option_grants
    year                INTEGER  – fiscal year of the grant disclosure
    options_granted     INTEGER  – number of stock-option awards granted in that year

Only the rows strictly necessary for the query are inserted.  We do, however,
insert one extra, irrelevant row (2013) so that downstream logic that scans the
whole table has something to ignore, but this is optional complexity only.

Run
---
python synthetic_db_generator.py --output synthetic_finance.db

The script **overwrites** the target file if it already exists.
"""
import argparse
import os
import sqlite3
import sys
from pathlib import Path

def create_connection(db_path: str):
    # Ensure parent directory exists
    Path(db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(db_path)

def init_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """CREATE TABLE IF NOT EXISTS stock_option_grants (
                year INTEGER PRIMARY KEY,
                options_granted INTEGER NOT NULL
            );"""
    )
    conn.commit()

def seed_data(conn: sqlite3.Connection):
    data = [
        (2013, 250_000),   # Irrelevant distractor row
        (2014, 0),         # From disclosure – no grants in 2014
        (2015, 0),         # From disclosure – no grants in 2015
    ]

    cur = conn.cursor()
    # idempotent insert/replace semantics so we can rerun safely
    cur.executemany(
        "INSERT OR REPLACE INTO stock_option_grants(year, options_granted) VALUES (?, ?);",
        data,
    )
    conn.commit()

def main(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args(argv)

    # Delete existing file to start cleanly (optional)
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = create_connection(args.output)
    try:
        init_schema(conn)
        seed_data(conn)
    finally:
        conn.close()

if __name__ == "__main__":
    main(sys.argv[1:])