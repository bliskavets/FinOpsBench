import argparse
import sqlite3
import os
import random
from typing import List, Tuple

"""
Augmented Synthetic Finance DB Generator
---------------------------------------
Compared to the minimal DB, the augmented version normalises the schema and
adds a substantial amount of *distractor* data (additional cash-flow line
items and fiscal years).  The path to the answer still exists, but an agent
has to pick the correct tables, rows and columns out of a richer
schema.

Schema overview
===============
1. fiscal_years
   id   INTEGER  PK
   year INTEGER  UNIQUE

2. cash_flow_items
   id   INTEGER  PK
   name TEXT     UNIQUE  -- e.g. "net cash provided by operating activities"

3. cash_flow_values
   year_id  INTEGER       -- FK → fiscal_years(id)
   item_id  INTEGER       -- FK → cash_flow_items(id)
   amount   INTEGER       -- stored in millions of USD
   PRIMARY KEY (year_id, item_id)

The correct answer depends on the *net cash provided by operating
activities* figures for 2011 and 2012, which are preserved exactly as in the
original scenario.  All other inserted rows merely add noise.
"""

# ---------------------------------------------------------------------------
# Data definition helpers
# ---------------------------------------------------------------------------
TARGET_ITEM_NAME = "net cash provided by operating activities"

# Values taken from the scenario (in millions)
OPERATING_CASH_VALUES = {
    2009: 15000,  # noise
    2010: 18000,  # noise
    2011: 20963,  # crucial
    2012: 18884,  # crucial
    2013: 20776,  # noise
    2014: 22000,  # noise
    2015: 23000,  # noise
}

# Some additional cash-flow line items with synthetic figures to distract LLMs
EXTRA_ITEMS = [
    "net cash used for investing activities",
    "net cash used for financing activities",
    "effect of exchange rate fluctuations on cash and cash equivalents",
    "net increase (decrease) in cash and cash equivalents",
    "depreciation and amortisation",
    "stock repurchases",
]

def _generate_random_amount() -> int:
    """Return a random integer that looks plausible as a cash-flow figure."""
    # Millions of USD, could be negative
    return random.randint(-25000, 25000)

# ---------------------------------------------------------------------------
# Build functions
# ---------------------------------------------------------------------------

def build_db(path: str):
    # Make sure we start from a clean slate so repeated runs are idempotent
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create schema ----------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE fiscal_years (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE cash_flow_items (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE cash_flow_values (
            year_id INTEGER NOT NULL,
            item_id INTEGER NOT NULL,
            amount  INTEGER NOT NULL,
            PRIMARY KEY (year_id, item_id),
            FOREIGN KEY (year_id) REFERENCES fiscal_years (id) ON DELETE CASCADE,
            FOREIGN KEY (item_id) REFERENCES cash_flow_items (id) ON DELETE CASCADE
        );
        """
    )

    # Populate fiscal_years --------------------------------------------------
    years_to_insert = sorted(OPERATING_CASH_VALUES.keys())
    cur.executemany("INSERT INTO fiscal_years (year) VALUES (?);", [(y,) for y in years_to_insert])

    # Populate cash_flow_items ----------------------------------------------
    # Make sure target item goes in first (lower id) just for determinism
    all_items: List[str] = [TARGET_ITEM_NAME] + EXTRA_ITEMS
    cur.executemany("INSERT INTO cash_flow_items (name) VALUES (?);", [(n,) for n in all_items])

    # Helper dicts for FK look-ups
    cur.execute("SELECT id, year FROM fiscal_years;")
    year_id_by_year = {year: _id for _id, year in cur.fetchall()}

    cur.execute("SELECT id, name FROM cash_flow_items;")
    item_id_by_name = {name: _id for _id, name in cur.fetchall()}

    # Populate cash_flow_values ---------------------------------------------
    rows: List[Tuple[int, int, int]] = []

    # First, insert the *real* operating-cash numbers
    for year, amount in OPERATING_CASH_VALUES.items():
        rows.append((year_id_by_year[year], item_id_by_name[TARGET_ITEM_NAME], amount))

    # Next, insert a bunch of random data for other line items
    for year in years_to_insert:
        for item in EXTRA_ITEMS:
            rows.append((year_id_by_year[year], item_id_by_name[item], _generate_random_amount()))

    cur.executemany(
        "INSERT INTO cash_flow_values (year_id, item_id, amount) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_db(args.output)
    print(f"Augmented synthetic database created at {args.output}")

if __name__ == "__main__":
    main()
