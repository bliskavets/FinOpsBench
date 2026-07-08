"""Synthetic database generator – AUGMENTED version (step 5)

This script creates **synthetic_finance.db** with a more elaborate schema than
in the initial stage so that the reasoning path to the sought-after answer
("average yearly Corporate capital expenditures for 2015 & 2014, in
millions") becomes longer and potentially more confusing for an agent.

Schema (v2)
-----------
1. segments
      id          INTEGER PRIMARY KEY AUTOINCREMENT
      name        TEXT    UNIQUE NOT NULL

2. capex_base
      segment_id  INTEGER NOT NULL  – FK → segments(id)
      year        INTEGER NOT NULL
      amount      REAL    NOT NULL  – *base* capital-expenditure figure
      PRIMARY KEY (segment_id, year)

3. capex_adjustments
      segment_id  INTEGER NOT NULL  – FK → segments(id)
      year        INTEGER NOT NULL
      adj_type    TEXT    NOT NULL  – e.g. "Reimbursement", "AccrualChange"
      amount      REAL    NOT NULL  – positive or negative, *adds to base*

   Several segments & years have zero or irrelevant adjustments to act as
   distractors.  For **Corporate** specifically, the numbers are set so that:
       2015 → base 30  +  (–5 reimbursement)     = 25
       2014 → base 50  +  (–2 reimbursement)     = 48

4. quarterly_capex  (completely irrelevant noise – never referenced by the
   official tools/plan)
      segment_id  INTEGER  FK → segments(id)
      year        INTEGER
      quarter     INTEGER CHECK(quarter BETWEEN 1 AND 4)
      amount      REAL

The presence of extra tables and many irrelevant rows makes direct guessing
harder while *still* allowing a deliberate series of joins/aggregations (to be
exposed via the augmented tools) to recover the correct final figures.
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

###############################################################################
# Static synthetic data                                                       #
###############################################################################

SEGMENTS: List[str] = [
    "Corporate",
    "North America E&P",
    "International E&P",
    "Oil Sands Mining",
    "Downstream",
    "Midstream",
]

# (segment_name, year, base_amount)
CAPEX_BASE: List[Tuple[str, int, float]] = [
    # ---- Corporate (the segment that matters) ----
    ("Corporate", 2015, 30.0),
    ("Corporate", 2014, 50.0),
    ("Corporate", 2013, 60.0),  # extra context
    ("Corporate", 2016, 28.0),  # noise
    # ---- Other segments (distractors) ----
    ("North America E&P", 2015, 2600.0),
    ("North America E&P", 2014, 4700.0),
    ("International E&P", 2015, 370.0),
    ("Oil Sands Mining", 2015, -5.0),  # negative base to simulate reimbursements
    ("Downstream", 2015, 900.0),
]

# (segment_name, year, adjustment_type, adjustment_amount)
# Positive amounts INCREASE cap-ex; negative DECREASE it.
CAPEX_ADJUSTMENTS: List[Tuple[str, int, str, float]] = [
    # -- Relevant adjustments for Corporate --
    ("Corporate", 2015, "Reimbursement", -5.0),
    ("Corporate", 2014, "Reimbursement", -2.0),
    # -- Irrelevant/zero adjustments for noise --
    ("Corporate", 2013, "TrueUp", 0.0),
    ("North America E&P", 2015, "AccrualChange", 53.0),
    ("Oil Sands Mining", 2015, "Reimbursement", -5.0),
]

# Optional noisy quarterly details (segment_name, year, quarter, amount)
QUARTERLY_CAPEX: List[Tuple[str, int, int, float]] = [
    ("Corporate", 2015, 1, 7.2),
    ("Corporate", 2015, 2, 6.8),
    ("Corporate", 2015, 3, 5.5),
    ("Corporate", 2015, 4, 10.5),
]

###############################################################################
# Helper functions                                                            #
###############################################################################

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segments (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS capex_base (
            segment_id INTEGER NOT NULL,
            year       INTEGER NOT NULL,
            amount     REAL    NOT NULL,
            PRIMARY KEY (segment_id, year),
            FOREIGN KEY (segment_id) REFERENCES segments(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS capex_adjustments (
            segment_id INTEGER NOT NULL,
            year       INTEGER NOT NULL,
            adj_type   TEXT    NOT NULL,
            amount     REAL    NOT NULL,
            FOREIGN KEY (segment_id) REFERENCES segments(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS quarterly_capex (
            segment_id INTEGER NOT NULL,
            year       INTEGER NOT NULL,
            quarter    INTEGER NOT NULL CHECK(quarter BETWEEN 1 AND 4),
            amount     REAL    NOT NULL,
            FOREIGN KEY (segment_id) REFERENCES segments(id)
        )
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Insert segments and keep mapping {name -> id}
    seg_id = {}
    for name in SEGMENTS:
        cur.execute("INSERT OR IGNORE INTO segments(name) VALUES (?)", (name,))
    conn.commit()

    rows = cur.execute("SELECT id, name FROM segments").fetchall()
    seg_id = {name: _id for _id, name in rows}

    # Base capex ------------------------------------------------------------
    cur.executemany(
        "INSERT OR REPLACE INTO capex_base(segment_id, year, amount) VALUES (?,?,?)",
        [
            (seg_id[name], year, amount)
            for name, year, amount in CAPEX_BASE
            if name in seg_id
        ],
    )

    # Adjustments -----------------------------------------------------------
    cur.executemany(
        "INSERT INTO capex_adjustments(segment_id, year, adj_type, amount) VALUES (?,?,?,?)",
        [
            (seg_id[name], year, adj_type, amount)
            for name, year, adj_type, amount in CAPEX_ADJUSTMENTS
            if name in seg_id
        ],
    )

    # Quarterly (noise) -----------------------------------------------------
    cur.executemany(
        "INSERT INTO quarterly_capex(segment_id, year, quarter, amount) VALUES (?,?,?,?)",
        [
            (seg_id[name], year, q, amount)
            for name, year, q, amount in QUARTERLY_CAPEX
            if name in seg_id
        ],
    )

    conn.commit()

###############################################################################
# Entry-point                                                                 #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite DB file to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.parent != Path(""):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    # Re-create database from scratch every time for determinism -------------
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
