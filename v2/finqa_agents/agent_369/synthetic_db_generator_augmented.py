import argparse
import sqlite3
from typing import List, Tuple

"""
This augmented database generator creates a more elaborate schema and populates
it with data for several years.  Only the 2007 data are needed for answering the
question, but the additional years and tables add noise that makes reasoning
harder for an agent.

Schema overview
---------------
1. tax_benefit_balances
   (year INTEGER, period TEXT CHECK(period IN ('beginning','ending')), balance REAL)
   Stores the opening and closing balances of unrecognised tax benefits by
   year.

2. tax_benefit_movements
   (id INTEGER PK, year INTEGER, item TEXT, amount REAL)
   Each row represents a reconciliation line-item that explains the change
   during the year.

3. tax_expenses  (noise table – not required for the solution)
   (year INTEGER, current REAL, deferred REAL)

More tables (e.g. interest_penalties) could be added, but the above already
creates sufficient distraction as multiple joins are now conceivable.
"""

BEGIN_END = (
    (2006, "beginning", 80),
    (2006, "ending", 70),
    (2007, "beginning", 70),
    (2007, "ending", 53),  # 70 + 12 + 3 – 23 – 6 – 3  = 53
    (2008, "beginning", 53),
    (2008, "ending", 60),  # fabricated
)

MOVEMENTS_2006: List[Tuple[int, str, float]] = [
    (2006, "additions current year", 5),
    (2006, "reductions current year", -10),
    (2006, "settlements", -5),
]

MOVEMENTS_2007: List[Tuple[int, str, float]] = [
    (2007, "additions based on tax positions related to the current year", 12),
    (2007, "additions for tax positions of prior years", 3),
    (2007, "reductions for tax positions related to the current year", -23),
    (2007, "settlements", -6),
    (2007, "expiration of statute of limitations", -3),
]

MOVEMENTS_2008: List[Tuple[int, str, float]] = [
    (2008, "additions current year", 15),
    (2008, "reductions", -8),
]

TAX_EXPENSE_NOISE = [
    (2006, 1500, 57),
    (2007, 1601, 80),
    (2008, 1700, 90),
]


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS tax_benefit_balances (
            year INTEGER NOT NULL,
            period TEXT NOT NULL CHECK(period IN ('beginning','ending')),
            balance REAL NOT NULL,
            PRIMARY KEY (year, period)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS tax_benefit_movements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            item TEXT NOT NULL,
            amount REAL NOT NULL
        )
        """
    )

    # A completely irrelevant table (noise) to mislead the agent
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS tax_expenses (
            year INTEGER PRIMARY KEY,
            current REAL,
            deferred REAL
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert balances
    cur.executemany(
        "INSERT OR REPLACE INTO tax_benefit_balances (year, period, balance) VALUES (?,?,?)",
        BEGIN_END,
    )

    # Insert movements
    all_movements: List[Tuple[int, str, float]] = (
        MOVEMENTS_2006 + MOVEMENTS_2007 + MOVEMENTS_2008
    )
    cur.executemany(
        "INSERT INTO tax_benefit_movements (year, item, amount) VALUES (?,?,?)",
        all_movements,
    )

    # Noise data
    cur.executemany(
        "INSERT OR REPLACE INTO tax_expenses (year, current, deferred) VALUES (?,?,?)",
        TAX_EXPENSE_NOISE,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance DB for the unrecognised tax benefits task."
    )
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path of SQLite DB to create",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
