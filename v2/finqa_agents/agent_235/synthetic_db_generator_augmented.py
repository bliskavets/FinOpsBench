"""Synthetic DB generator (augmented version).

This *augmented* generator builds a noticeably richer schema than the
minimal version created in the earlier steps.  The idea is to keep the
information required to answer the target question –
    "How much has the balance changed from 2013 to 2015?" –
available, but buried inside a more realistic, multi-table ledger that also
contains a few decoy years and extra movements.

Schema overview
===============

1. beginning_balances
   -------------------
   Holds the signed opening valuation-allowance balance for the given
   fiscal year (amounts are **thousands of USD**).

       year                INTEGER  PRIMARY KEY
       balance_thousands   INTEGER  NOT NULL

2. valuation_allowance_movements
   ------------------------------
   Stores all intra-year movements that reconcile the beginning balance
   to the ending balance.  Positive numbers *increase* the (negative)
   allowance, negative numbers *decrease* it.

       id                  INTEGER  PRIMARY KEY AUTOINCREMENT
       year                INTEGER  NOT NULL   -- FK ⇒ beginning_balances.year
       movement_type       TEXT     NOT NULL   -- e.g. 'utilization_NOL', etc.
       amount_thousands    INTEGER  NOT NULL

The ending balance for any year therefore equals:

    ending_balance = beginning_balance + Σ movements.amount_thousands

Only *2013* through *2015* are relevant to the puzzle, but additional
noise rows for 2012 and 2016 are inserted to increase the search space.
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Synthetic data (all figures in *thousands* of USD, signed integers)
# ---------------------------------------------------------------------------

BEGINNING_BALANCES: List[Tuple[int, int]] = [
    # (year, opening balance)
    (2012, -30000),  # purely distractive
    (2013, -28464),  # starting point that matters
    (2014, -28464),  # equals 2013 ending balance
    (2015,  -7199),  # equals 2014 ending balance
    (2016,  -3823),  # equals 2015 ending balance (distractive)
]

# Movement rows: (year, movement_type, amount)
MOVEMENTS: List[Tuple[int, str, int]] = [
    # 2012 – distractive
    (2012, "utilization_NOL",   1500),
    (2012, "foreign_tax_credit", 5000),

    # 2013 – no movements recorded (helps demonstrate the empty-set path)

    # 2014 – real movements per the narrative
    (2014, "utilization_NOL",          2822),
    (2014, "foreign_tax_credit",      18061),
    (2014, "other_adjustments",         382),

    # 2015 – real movements per the narrative
    (2015, "utilization_NOL",          3387),
    (2015, "other_adjustments",         -11),

    # 2016 – distractive again
    (2016, "utilization_NOL",          2000),
]

# ---------------------------------------------------------------------------
# Helper – build DB
# ---------------------------------------------------------------------------

def _build_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE beginning_balances (
            year INTEGER PRIMARY KEY,
            balance_thousands INTEGER NOT NULL
        );

        CREATE TABLE valuation_allowance_movements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            movement_type TEXT NOT NULL,
            amount_thousands INTEGER NOT NULL,
            FOREIGN KEY (year) REFERENCES beginning_balances(year)
        );
        """
    )
    conn.commit()


def _populate_tables(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Insert opening balances
    cur.executemany(
        "INSERT INTO beginning_balances (year, balance_thousands) VALUES (?, ?)",
        BEGINNING_BALANCES,
    )

    # Insert movement rows
    cur.executemany(
        """
        INSERT INTO valuation_allowance_movements (year, movement_type, amount_thousands)
        VALUES (?, ?, ?)
        """,
        MOVEMENTS,
    )

    conn.commit()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def build_database(db_path: Path) -> None:
    """Create a fresh sqlite DB at *db_path* populated with the augmented schema."""
    if db_path.exists():
        db_path.unlink()

    with sqlite3.connect(db_path) as conn:
        _build_schema(conn)
        _populate_tables(conn)


def main() -> None:  # pragma: no cover
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="File path for the generated sqlite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()