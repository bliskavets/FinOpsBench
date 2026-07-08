#!/usr/bin/env python3
"""
synthetic_db_generator_augmented.py – FIXED
=========================================
Creates an augmented SQLite database that models a realistic, multi-table
environment yet still preserves the crucial fact required to answer the
benchmark question:

    How many total stock options were granted in 2014 and 2015 combined?

This version **fixes** the syntax errors present in the previous submission –
all SQL statements that span multiple lines are now expressed with triple
quotes so Python can parse them correctly.
"""
from __future__ import annotations

import argparse
import os
import sqlite3
import sys
from pathlib import Path

DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def create_connection(db_path: str) -> sqlite3.Connection:
    """Return a SQLite connection with foreign-key support enabled."""
    Path(db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------

def init_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.execute(
        """CREATE TABLE IF NOT EXISTS company (
                company_id   INTEGER PRIMARY KEY,
                name         TEXT NOT NULL UNIQUE
            );"""
    )

    cur.execute(
        """CREATE TABLE IF NOT EXISTS division (
                division_id  INTEGER PRIMARY KEY,
                company_id   INTEGER NOT NULL,
                name         TEXT NOT NULL,
                FOREIGN KEY (company_id) REFERENCES company(company_id)
            );"""
    )

    cur.execute(
        """CREATE TABLE IF NOT EXISTS grant_program (
                program_id   INTEGER PRIMARY KEY,
                division_id  INTEGER NOT NULL,
                name         TEXT NOT NULL,
                award_type   TEXT NOT NULL,
                FOREIGN KEY (division_id) REFERENCES division(division_id)
            );"""
    )

    cur.execute(
        """CREATE TABLE IF NOT EXISTS grant_year_details (
                program_id     INTEGER NOT NULL,
                fiscal_year    INTEGER NOT NULL,
                grants_awarded INTEGER NOT NULL,
                PRIMARY KEY (program_id, fiscal_year),
                FOREIGN KEY (program_id) REFERENCES grant_program(program_id)
            );"""
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Seeding functions
# ---------------------------------------------------------------------------

def seed_core_entities(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    companies = [
        (1, "ExampleCorp PLC"),   # focal company
        (2, "Globex International"),  # distractor
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO company(company_id, name) VALUES (?, ?);",
        companies,
    )

    divisions = [
        (10, 1, "Corporate Centre"),
        (11, 1, "Regional Operations"),
        (20, 2, "HQ"),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO division(division_id, company_id, name) VALUES (?, ?, ?);",
        divisions,
    )

    programs = [
        (100, 10, "Employee Stock Option Plan", "stock_options"),  # relevant
        (101, 10, "Restricted Stock Units", "rsu"),               # irrelevant type
        (102, 11, "Int'l Option Plan", "stock_options"),          # distractor
        (200, 20, "Globex Equity Incentive", "stock_options"),    # other company
    ]
    cur.executemany(
        """INSERT OR REPLACE INTO grant_program(program_id, division_id, name, award_type)
           VALUES (?, ?, ?, ?);""",
        programs,
    )

    conn.commit()


def seed_grant_year_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    rows = [
        # program_id, fiscal_year, grants_awarded
        # Relevant program (100)
        (100, 2013, 250_000),  # distractor
        (100, 2014, 0),        # true fact 1
        (100, 2015, 0),        # true fact 2
        (100, 2016, 100_000),  # distractor
        # Same company, other division
        (102, 2014, 75_000),
        (102, 2015, 80_000),
        # RSU program – different award_type
        (101, 2014, 60_000),
        (101, 2015, 65_000),
        # Other company
        (200, 2014, 120_000),
        (200, 2015, 125_000),
    ]

    cur.executemany(
        """INSERT OR REPLACE INTO grant_year_details(program_id, fiscal_year, grants_awarded)
           VALUES (?, ?, ?);""",
        rows,
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args(argv)

    if os.path.exists(args.output):
        os.remove(args.output)

    conn = create_connection(args.output)
    try:
        init_schema(conn)
        seed_core_entities(conn)
        seed_grant_year_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    # Pass through CLI arguments excluding script name
    main(sys.argv[1:])
