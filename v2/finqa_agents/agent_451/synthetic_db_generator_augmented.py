import argparse
import sqlite3
import random
from typing import List, Tuple

"""
Augmented synthetic database generator for the Asset-Retirement-Obligation task
------------------------------------------------------------------------------
The *basic* version stored only the 2007 opening / closing ARO data in one
single table which made the reasoning path extremely short (two values and one
formula).

This **augmented** version introduces additional tables, extra years and
unrelated financial metrics so that an agent must take multiple hops and avoid
various distracting data points before it can arrive at the correct answer.

Schema overview
===============
1. years
   ├─ year        INTEGER  PRIMARY KEY
   └─ prev_year   INTEGER  NOT NULL  (self-referencing FK)

   Keeps an explicit mapping from *year → previous fiscal year* so that the
   agent first has to resolve 2007 → 2006 before it can pull the baseline
   figure.  The mapping is redundant from a human point of view yet forces an
   additional DB lookup.

2. aro_ending_balances
   ├─ year          INTEGER PRIMARY KEY
   └─ balance_mil   REAL    NOT NULL   (values in millions USD)

   Holds *ending* Asset-Retirement-Obligation balances for multiple fiscal
   years (2004-2008).  Only 2006 and 2007 are relevant, the others are
   distractors.

3. liabilities_incurred (decoy table)
   ├─ year        INTEGER
   └─ amount_mil REAL

   Contains random liabilities-incurred figures; these are **not** needed to
   answer the target question but provide extra noise.
"""

###############################################################################
# Helper functions to build and populate each table                           #
###############################################################################

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # 1️⃣  years (for previous-year lookup)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS years (
            year INTEGER PRIMARY KEY,
            prev_year INTEGER NOT NULL
        );
        """
    )

    # 2️⃣  ARO ending balances
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS aro_ending_balances (
            year INTEGER PRIMARY KEY,
            balance_mil REAL NOT NULL
        );
        """
    )

    # 3️⃣  Decoy table: liabilities incurred (not required for the answer)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS liabilities_incurred (
            year INTEGER,
            amount_mil REAL
        );
        """
    )

    conn.commit()


def populate_years_table(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    # Years 2004-2008 plus some distractors
    years: List[Tuple[int, int]] = [
        (2004, 2003),
        (2005, 2004),
        (2006, 2005),
        (2007, 2006),  #  <-- mapping needed in the solution path
        (2008, 2007),
        (2009, 2008),
    ]
    cur.executemany("INSERT OR REPLACE INTO years (year, prev_year) VALUES (?,?);", years)
    conn.commit()


def populate_aro_balances(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    # Ending balances for several years (figures in millions USD)
    balances = {
        2004: 1000.0,
        2005: 1020.0,
        2006: 1044.0,  # ← baseline
        2007: 1134.0,  # ← comparison value
        2008: 965.0,   # drop due to divestitures – irrelevant for the task
    }
    cur.executemany(
        "INSERT OR REPLACE INTO aro_ending_balances (year, balance_mil) VALUES (?,?);",
        list(balances.items()),
    )
    conn.commit()


def populate_liabilities_decoy(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    rows: List[Tuple[int, float]] = []
    for year in range(2004, 2009):
        # fabricate some random numbers purely for distraction
        rows.append((year, round(random.uniform(10.0, 120.0), 1)))
    cur.executemany(
        "INSERT OR REPLACE INTO liabilities_incurred (year, amount_mil) VALUES (?,?);",
        rows,
    )
    conn.commit()


def main(db_path: str = "synthetic_finance.db") -> None:
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_years_table(conn)
        populate_aro_balances(conn)
        populate_liabilities_decoy(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic SQLite DB for the ARO percentage-change task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path of the SQLite database file to create",
    )
    args = parser.parse_args()

    main(args.output)