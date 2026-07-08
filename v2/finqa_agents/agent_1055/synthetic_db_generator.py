"""synthetic_db_generator.py
This script builds a **minimal** sqlite database that is sufficient to answer the
question:

    "What are the total undiscounted minimum capital lease obligations in
     millions without considering the assets under construction as of
     December 31, 2008?"

Schema (small on purpose):

1. lease_capital
   • year TEXT PRIMARY KEY – the time-bucket label that appears in the table
   • obligation_mil INTEGER – the undiscounted minimum capital-lease cash-outflow
     for that bucket (in millions of USD)

2. footnote_amounts
   • item TEXT PRIMARY KEY – identifier of a specific foot-note figure
   • amount_mil INTEGER – the value (in millions)

The only foot-note we actually need is the 335 million that relates to assets
under construction (labelled "assets_under_construction_2008").

The script accepts an argument `--output` that points to where the sqlite file
should be written (defaults to `synthetic_finance.db`).
"""

import argparse
import sqlite3
from pathlib import Path


CAPITAL_LEASE_ROWS = [
    ("2009", 40),
    ("2010", 45),
    ("2011", 47),
    ("2012", 60),
    ("2013", 39),
    ("later years", 426),
]

# Foot-note (a): 335 million of the capital-lease total relates to assets under
# construction as of 31-Dec-2008.
FOOTNOTE_ROWS = [
    ("assets_under_construction_2008", 335),
]


def build_db(db_path: Path) -> None:
    """Create the sqlite file at ``db_path`` and populate it with data."""

    if db_path.exists():
        db_path.unlink()  # ensure a clean build every time

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # Create tables
        cur.execute(
            """
            CREATE TABLE lease_capital (
                year TEXT PRIMARY KEY,
                obligation_mil INTEGER NOT NULL
            )
            """
        )

        cur.execute(
            """
            CREATE TABLE footnote_amounts (
                item TEXT PRIMARY KEY,
                amount_mil INTEGER NOT NULL
            )
            """
        )

        # Populate
        cur.executemany(
            "INSERT INTO lease_capital (year, obligation_mil) VALUES (?, ?)",
            CAPITAL_LEASE_ROWS,
        )

        cur.executemany(
            "INSERT INTO footnote_amounts (item, amount_mil) VALUES (?, ?)",
            FOOTNOTE_ROWS,
        )

        conn.commit()



def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be created",
    )
    args = parser.parse_args()

    build_db(Path(args.output))


if __name__ == "__main__":
    main()