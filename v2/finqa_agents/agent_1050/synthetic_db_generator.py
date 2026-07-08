#!/usr/bin/env python3
"""
synthetic_db_generator.py

Creates a minimal SQLite database that contains the facts required to answer

    "What percentage of specialty businesses sales were due to chemicals sales in 2005?"

Schema
------
1. segment_sales
   • year              INTEGER
   • segment_name      TEXT
   • sales_millions    INTEGER   -- dollar amount in millions

2. chemical_sales
   • year              INTEGER
   • sales_millions    INTEGER   -- dollar amount in millions

Only the rows strictly necessary for deriving the answer are inserted.  Extra rows
will be added later in the *augmented* generator.

The script takes one argument:
    --output  Path to the SQLite database file to create (default: synthetic_finance.db)
"""

import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Constants – data taken from the scenario excerpt
# ---------------------------------------------------------------------------

SEGMENT_TOTAL_2005 = 915  # specialty businesses & other – in millions
CHEMICAL_SALES_2005 = 692  # chemicals sales – in millions

# Additional rows for a tiny bit of realism (not needed for the answer but
# useful for basic sanity-checks)
EXTRA_SEGMENT_ROWS = [
    (2004, "specialty businesses and other", 1120),
    (2003, "specialty businesses and other", 1235),
]
EXTRA_CHEMICAL_ROWS = [
    (2004, 672),
    (2003, 625),
]

# ---------------------------------------------------------------------------
# Helper to (re)create tables
# ---------------------------------------------------------------------------

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS segment_sales (
            year           INTEGER NOT NULL,
            segment_name   TEXT    NOT NULL,
            sales_millions INTEGER NOT NULL,
            PRIMARY KEY (year, segment_name)
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS chemical_sales (
            year           INTEGER PRIMARY KEY,
            sales_millions INTEGER NOT NULL
        );
    """)

    conn.commit()

# ---------------------------------------------------------------------------
# Data insertion
# ---------------------------------------------------------------------------

def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert the primary rows needed to answer the question
    cur.execute(
        "INSERT OR REPLACE INTO segment_sales (year, segment_name, sales_millions) VALUES (?, ?, ?);",
        (2005, "specialty businesses and other", SEGMENT_TOTAL_2005),
    )
    cur.execute(
        "INSERT OR REPLACE INTO chemical_sales (year, sales_millions) VALUES (?, ?);",
        (2005, CHEMICAL_SALES_2005),
    )

    # Insert a couple of extra years so that simple heuristics that pick the
    # *first* row may be misled (makes life marginally harder for future agents).
    cur.executemany(
        "INSERT OR REPLACE INTO segment_sales (year, segment_name, sales_millions) VALUES (?, ?, ?);",
        EXTRA_SEGMENT_ROWS,
    )
    cur.executemany(
        "INSERT OR REPLACE INTO chemical_sales (year, sales_millions) VALUES (?, ?);",
        EXTRA_CHEMICAL_ROWS,
    )

    conn.commit()

# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure the parent directory exists
    if db_path.parent != Path("."):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        create_tables(conn)
        populate_data(conn)

    print(f"Synthetic database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
