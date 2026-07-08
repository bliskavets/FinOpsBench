import argparse
import sqlite3
from pathlib import Path

"""Synthetic database generator (initial version).

This script builds a minimal SQLite database that contains exactly the
information required to answer the question:
    «As of December 31 2017, what was the percent of the net cash *used for
    investing activities* to the net cash *provided by operating activities*?»

Schema (very small on purpose):
    Table: cash_flows
        id              INTEGER  PRIMARY KEY AUTOINCREMENT
        year            INTEGER  -- fiscal year (e.g. 2017)
        category        TEXT     -- e.g. "operating", "investing"
        amount_million  REAL     -- signed amount in millions USD

Only the rows that are strictly needed for the calculation are inserted, plus
some extra years so that the table looks realistic.
"""

################################################################################
# Data to seed into the database
################################################################################

CASH_FLOW_ROWS = [
    # year, category, amount (in millions USD)
    (2017, "operating",  22110),   # Net cash PROVIDED by operating activities
    (2017, "investing", -15762),   # Net cash USED for investing activities

    # historical context (not necessary for the answer but useful for realism)
    (2016, "operating",  21808),
    (2016, "investing", -25817),

    (2015, "operating",  19018),
    (2015, "investing",  -8183),
]

################################################################################
# Generator routine
################################################################################

def build_database(path: Path) -> None:
    """Create SQLite database at *path* and populate it with synthetic data."""
    # Ensure parent directory exists
    path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(path) as conn:
        c = conn.cursor()

        # 1. Create table (drop if already exists to allow re-generation)
        c.execute("DROP TABLE IF EXISTS cash_flows")
        c.execute(
            """
            CREATE TABLE cash_flows (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                year INTEGER NOT NULL,
                category TEXT NOT NULL,
                amount_million REAL NOT NULL
            )
            """
        )

        # 2. Insert rows
        c.executemany(
            "INSERT INTO cash_flows (year, category, amount_million) VALUES (?, ?, ?)",
            CASH_FLOW_ROWS,
        )

        conn.commit()

################################################################################
# CLI entry-point
################################################################################

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance database (initial version)")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to save the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(Path(args.output))
