#!/usr/bin/env python3
"""
synthetic_db_generator_augmented.py

Augmented version of the synthetic database builder for the financial
scenario.  Compared to the minimal database produced by
*synthetic_db_generator.py* this script introduces a richer schema with
several tables and a noticeably larger amount of data whose majority is
irrelevant for answering the specific question at hand.  The goal is to make
automated reasoning more difficult (longer paths, potential distractors)
while still allowing the correct answer to remain discoverable through the
appropriate abstractions.
"""

import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Helper – hard-coded synthetic data -----------------------------------------
# ---------------------------------------------------------------------------

AccountRow = Tuple[int, str, str, int]       # (id, name, type, is_current)
AmountRow  = Tuple[int, int, int, float]     # (record_id, account_id, year, amount)

# 1) Accounts (a selection – many are purely for noise)
ACCOUNTS_DATA: List[AccountRow] = [
    (1, "cash and equivalents",                   "asset",     1),
    (2, "short-term borrowings",                  "liability", 1),  # current
    (3, "current portion of long-term debt",      "liability", 1),  # current
    (4, "long-term debt",                         "liability", 0),
    (5, "total debt",                              "liability", 0),
    (6, "accounts payable",                       "liability", 1),  # current – noise
    (7, "inventory",                              "asset",     1),
    (8, "goodwill",                               "asset",     0),
    (9, "sales revenue",                          "revenue",   0),
    (10, "cost of goods sold",                    "expense",   0),
]

# 2) Yearly amounts – *only a subset is relevant for the answer*
AMOUNTS_DATA: List[AmountRow] = [
    # 2013 ------------------------------------------------------------------
    (1, 1, 2013, 1642.1),   # cash
    (2, 2, 2013,  179.1),   # short-term borrowings
    (3, 3, 2013,  353.6),   # current portion of long-term debt
    (4, 4, 2013, 1129.8),   # long-term debt
    (5, 5, 2013, 1662.5),   # total debt (redundant)
    (6, 6, 2013,    0.0),   # accounts payable – set to zero to keep ratio intact
    (7, 7, 2013,  925.4),   # inventory               (noise)
    (8, 8, 2013, 1523.0),   # goodwill                (noise)
    (9, 9, 2013, 7810.7),   # sales revenue           (noise)
    (10,10,2013, 4210.5),   # COGS                    (noise)

    # 2012 ------------------------------------------------------------------
    (11,1, 2012, 2590.8),
    (12,2, 2012,  172.1),
    (13,3, 2012,  216.6),
    (14,4, 2012, 2060.8),
    (15,5, 2012, 2449.5),
    (16,6, 2012,   60.0),

    # 2014 – extra distracting data -----------------------------------------
    (17,2, 2014,  210.0),
    (18,3, 2014,  315.0),
    (19,4, 2014, 1100.0),
]

# 3) Notes (irrelevant for the computation – illustrative only) -------------
NOTES_DATA = [
    (1, 2013, "Foreign exchange impacted cash by −94.1 in 2013."),
    (2, 2012, "Proceeds from Facebook sale recognised in investing CF."),
]

# ---------------------------------------------------------------------------
# Database creation logic ----------------------------------------------------
# ---------------------------------------------------------------------------

def create_database(db_path: Path) -> None:
    """(Re)create the SQLite database with the augmented schema and data."""
    if db_path.exists():
        db_path.unlink()  # ensure a clean slate for deterministic behaviour

    with sqlite3.connect(db_path) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")

        # --- Schema --------------------------------------------------------
        conn.executescript(
            """
            CREATE TABLE accounts (
                account_id   INTEGER PRIMARY KEY,
                account_name TEXT UNIQUE NOT NULL,
                account_type TEXT NOT NULL,
                is_current   INTEGER NOT NULL  -- 1 = current item, 0 = non-current
            );

            CREATE TABLE yearly_amounts (
                record_id   INTEGER PRIMARY KEY,
                account_id  INTEGER NOT NULL,
                fiscal_year INTEGER NOT NULL,
                amount      REAL    NOT NULL,
                FOREIGN KEY (account_id) REFERENCES accounts(account_id)
            );

            CREATE TABLE notes (
                note_id     INTEGER PRIMARY KEY,
                fiscal_year INTEGER NOT NULL,
                note_text   TEXT    NOT NULL
            );
            """
        )

        # --- Data insertion ------------------------------------------------
        conn.executemany(
            """INSERT INTO accounts (account_id, account_name, account_type, is_current)
                VALUES (?, ?, ?, ?);""",
            ACCOUNTS_DATA,
        )

        conn.executemany(
            """INSERT INTO yearly_amounts (record_id, account_id, fiscal_year, amount)
                VALUES (?, ?, ?, ?);""",
            AMOUNTS_DATA,
        )

        conn.executemany(
            "INSERT INTO notes (note_id, fiscal_year, note_text) VALUES (?, ?, ?);",
            NOTES_DATA,
        )

        conn.commit()

# ---------------------------------------------------------------------------
# CLI entry-point -----------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Build the augmented synthetic finance SQLite database."""
    parser = argparse.ArgumentParser(description="Build augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("synthetic_finance.db"),
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    create_database(args.output)
    print(f"Augmented synthetic finance database created at {args.output.resolve()}")


if __name__ == "__main__":
    main()
