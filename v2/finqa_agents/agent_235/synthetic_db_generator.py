"""Synthetic DB generator for the initial (non-augmented) environment.
It builds the minimum schema that allows answering the question:
"How much has the balance changed from 2013 to 2015?"

A single table `valuation_allowance_changes` is created that keeps the year-end
balance (in thousands) for each fiscal year mentioned in the scenario.

The script takes one argument:
    --output  Path where the sqlite database should be written (defaults to
              "synthetic_finance.db")

Usage example:
    python synthetic_db_generator.py --output synthetic_finance.db
"""

import argparse
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Hard-coded synthetic data derived from the scenario.  Only the values that
# are necessary to compute the 2013→2015 balance change are inserted.  The
# balances are stored as *signed* integers representing thousands of USD.
# ---------------------------------------------------------------------------

VALUATION_ALLOWANCE_ROWS = [
    # year, balance_thousands
    (2013, -28464),
    (2014, -7199),
    (2015,  -3823),
]


def build_database(db_path: Path):
    """Create the sqlite database with the minimal required schema/data."""
    if db_path.exists():
        db_path.unlink()  # Start from a clean slate each time

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE valuation_allowance_changes (
            year INTEGER PRIMARY KEY,
            balance_thousands INTEGER NOT NULL
        )
        """
    )

    # Insert synthetic rows
    cur.executemany(
        "INSERT INTO valuation_allowance_changes (year, balance_thousands) VALUES (?, ?)",
        VALUATION_ALLOWANCE_ROWS,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI ENTRY POINT
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Path to write the generated sqlite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
