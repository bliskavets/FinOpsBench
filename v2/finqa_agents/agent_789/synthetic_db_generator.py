import argparse
import os
import sqlite3
from datetime import datetime


"""Synthetic database generator for the financial-scenario task.

This script builds the *minimal* schema required to answer the question
regarding the change in the interest-payable rate between two specific
dates (August 2012 and December 2014).

The objective is **not** to recreate the whole SEC filing but only the
bits that an agent might logically query through high-level tools
(`tools.py`).

Schema (v1 – non-augmented):
---------------------------------------------------------------------
Table: interest_rate_modifications
    id                  INTEGER PRIMARY KEY AUTOINCREMENT
    event_month_year     TEXT        -- e.g. "august 2012"
    effective_rate_pct   REAL        -- e.g. 3.32  (for 3.32%)
    notes                TEXT        -- free-form description (optional)

Only three rows are inserted – two that are essential to the answer and
one decoy row mirroring the 4.73 % rate also mentioned in the passage.
"""


def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS interest_rate_modifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_month_year TEXT NOT NULL,
            effective_rate_pct REAL NOT NULL,
            notes TEXT
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection) -> None:
    """Populate the table with the minimal dataset."""
    data = [
        ("august 2012", 3.32, "Forward-starting swap fixed the rate at 3.32 % on the 2022 notes."),
        ("december 2014", 3.11, "Forward-starting swap fixed the rate at 3.11 % on the 2025 notes."),
        # Decoy – present in the narrative but not needed for the target calculation.
        ("august 2012", 4.73, "Forward-starting swap fixed the rate at 4.73 % on the 2043 notes (decoy)."),
    ]

    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO interest_rate_modifications (event_month_year, effective_rate_pct, notes)
        VALUES (?, ?, ?);
        """,
        data,
    )
    conn.commit()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite file will be created/overwritten.",
    )
    args = parser.parse_args()

    # Ensure the directory exists; remove any pre-existing file to start fresh.
    db_path = args.output
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    if os.path.exists(db_path):
        os.remove(db_path)

    # Build DB.
    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        seed_data(conn)

    print(f"Synthetic finance DB generated at: {db_path}")


if __name__ == "__main__":
    main()
