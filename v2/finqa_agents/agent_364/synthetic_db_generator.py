#!/usr/bin/env python
"""
Synthetic Database Generator (Step 2)
------------------------------------
Creates an SQLite database that contains just enough information to answer the question:
    "What is the difference between the statutory tax rate and the effective tax rate for international operations in 2018?"

The relevant figure is the value sitting in the financial footnote row *"taxes on international operations (1)"* for the fiscal year 2018, i.e. **-7.3**.

Schema (minimal for the current step):

    Table: tax_adjustments
        id          INTEGER PRIMARY KEY
        year        INTEGER NOT NULL
        category    TEXT NOT NULL        -- e.g. 'international_operations', 'nondeductible_expenses', ...
        amount      REAL NOT NULL        -- signed numeric value of the adjustment / difference

The table will be pre-populated with three years of data (2016-2018) for the category
`international_operations`.  Additional categories / rows will be added in later (augmented) steps.

Usage
-----
    python synthetic_db_generator.py --output synthetic_finance.db
"""
import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Hard-coded data mirroring the scenario
# ---------------------------------------------------------------------------
INTL_OPS_DATA = [
    # (year, amount)
    (2018, -7.3),
    (2017, -30.3),
    (2016, -12.2),
]

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS tax_adjustments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            amount REAL NOT NULL
        );
        """
    )
    conn.commit()


def insert_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO tax_adjustments (year, category, amount)
        VALUES (?, 'international_operations', ?);
        """,
        INTL_OPS_DATA,
    )
    conn.commit()

# ---------------------------------------------------------------------------
# Main routine
# ---------------------------------------------------------------------------

def main(db_path: Path):
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        insert_data(conn)
    finally:
        conn.close()

# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    main(Path(args.output))
