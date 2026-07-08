#!/usr/bin/env python3
"""
synthetic_db_generator.py
---------------------------------
Build a minimal SQLite database that contains just the information needed to
compute the requested percentage for fiscal-year 2006.  The goal of this first
(non-augmented) generator is clarity and correctness, *not* complexity.

The script creates a database file (default: ``synthetic_finance.db``) that
contains one table, ``capital_structure``.  Each row stores a metric reported
for a given fiscal year, expressed in millions of dollars.

Schema
------
capital_structure(
    fiscal_year INTEGER,          -- e.g. 2006
    metric       TEXT,            -- e.g. "current_portion_long_term_debt"
    amount_mn    REAL             -- value in millions
);

For the present task we only need two rows (both for 2006) but the table is
structured to allow simple extension later.
"""

import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Hard-coded data extracted from the scenario
# ---------------------------------------------------------------------------
CAPITAL_STRUCTURE_ROWS = [
    # fiscal_year, metric,                            amount (millions)
    (2006, "current_portion_long_term_debt",          2131),
    (2006, "total_debt",                              6049),
]


def create_db(db_path: Path) -> None:
    """Create the SQLite DB at *db_path* and populate it with the rows above."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it exists (overwrite behaviour keeps reruns idempotent)
    cur.execute("DROP TABLE IF EXISTS capital_structure")

    # Create schema
    cur.execute(
        """
        CREATE TABLE capital_structure (
            fiscal_year INTEGER NOT NULL,
            metric       TEXT    NOT NULL,
            amount_mn    REAL    NOT NULL,
            PRIMARY KEY (fiscal_year, metric)
        )
        """
    )

    # Insert the rows
    cur.executemany(
        "INSERT INTO capital_structure (fiscal_year, metric, amount_mn) VALUES (?,?,?)",
        CAPITAL_STRUCTURE_ROWS,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="File path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    create_db(db_path)
    print(f"[synthetic_db_generator] Database successfully created at {db_path}")


if __name__ == "__main__":
    main()
