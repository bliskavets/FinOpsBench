#!/usr/bin/env python3
"""
synthetic_db_generator.py

Creates a minimal SQLite database containing only the information necessary
for computing the percentage increase in Cadence’s goodwill gross carrying
amount between the beginning of fiscal-year 2015 and the end of fiscal-year
2016.

The generated database file path is supplied with the ``--output`` argument
(default will be ``synthetic_finance.db`` when executed by the harness).
"""

import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Synthetic data
# ---------------------------------------------------------------------------

GOODWILL_BALANCES = [
    # date, description, amount in thousands USD
    ("2015-01-03", "Balance as of January 3 2015", 553_767),
    ("2016-12-31", "Balance as of December 31 2016", 572_764),
]

# ---------------------------------------------------------------------------
# Generator logic
# ---------------------------------------------------------------------------

def create_database(path: Path):
    """Generate the SQLite database containing one table with goodwill data."""

    if path.exists():
        path.unlink()  # recreate from scratch to ensure determinism

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # One simple table for the initial environment.  The augmented generator
    # in a later step will normalise this further and add decoy data.
    cur.execute(
        """
        CREATE TABLE goodwill_balances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            balance_date TEXT NOT NULL,
            description TEXT NOT NULL,
            amount_thousands INTEGER NOT NULL
        )
        """
    )

    cur.executemany(
        "INSERT INTO goodwill_balances (balance_date, description, amount_thousands) VALUES (?, ?, ?)",
        GOODWILL_BALANCES,
    )

    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be created.",
    )
    args = parser.parse_args()

    output_path = Path(args.output)
    create_database(output_path)

if __name__ == "__main__":
    main()
