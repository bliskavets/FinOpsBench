import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py

This script builds a **minimal** SQLite database that contains exactly the
pieces of information required to calculate

    "the approximate fair value of the shares that vested in 2009".

Two tables are created:

1. award_movements  – movements of stock-based awards during a year.
       id              INTEGER PRIMARY KEY
       year            INTEGER
       movement_type   TEXT    -- e.g. 'vested', 'new', 'cancelled' …
       absolute_shares INTEGER  -- positive number of shares affected

   Only one row is strictly necessary for the task (the 2009 vesting), but we
   also add a few extra rows (new awards, cancellations) to resemble the real
   disclosure and make sure the column design makes sense.

2. vesting_prices   – weighted-average market value per share for the vestings
       year          INTEGER PRIMARY KEY
       price_per_shr REAL

With these two tables, the answer is obtained by:
   SELECT absolute_shares * price_per_shr
   FROM award_movements AS a
   JOIN vesting_prices  AS p USING (year)
   WHERE a.year = 2009 AND a.movement_type = 'vested';

The generator can be invoked as:
   python synthetic_db_generator.py --output synthetic_finance.db
"""

DEFAULT_DB_NAME = "synthetic_finance.db"


def build_db(path: Path) -> None:
    # Connect (this will create the file if it does not exist)
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Ensure foreign keys are enforced (not strictly needed here)
    cur.execute("PRAGMA foreign_keys = ON;")

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS award_movements (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            year            INTEGER NOT NULL,
            movement_type   TEXT    NOT NULL,
            absolute_shares INTEGER NOT NULL CHECK(absolute_shares >= 0)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS vesting_prices (
            year           INTEGER PRIMARY KEY,
            price_per_shr  REAL NOT NULL CHECK(price_per_shr >= 0)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate with the minimal yet realistic data set
    # ------------------------------------------------------------------
    # Data replicated from the narrative
    data_movements = [
        # year, movement_type, absolute_shares
        (2009, "unvested_open",        226_210_859),
        (2009, "new",                  162_193_923),
        (2009, "cancelled",             51_873_773),
        (2009, "deleted",                   568_377),
        (2009, "vested",               148_011_884),  # the key row for the task
        (2009, "unvested_close",       187_950_748),
    ]

    cur.executemany(
        "INSERT INTO award_movements (year, movement_type, absolute_shares) VALUES (?,?,?);",
        data_movements,
    )

    # Weighted-average market value for shares that vested in 2009
    cur.execute(
        "INSERT OR REPLACE INTO vesting_prices (year, price_per_shr) VALUES (?, ?);",
        (2009, 3.64),
    )

    # Commit and close
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the vesting question.")
    parser.add_argument(
        "--output",
        type=str,
        default=DEFAULT_DB_NAME,
        help="Path to the sqlite database file to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    build_db(db_path)


if __name__ == "__main__":
    main()
