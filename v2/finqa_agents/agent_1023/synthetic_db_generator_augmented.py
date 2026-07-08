#!/usr/bin/env python
"""
synthetic_db_generator_augmented.py

Step 5 – Build a *richer* synthetic SQLite database that still contains
all information necessary to answer the question

    "what is the total value of restricted stock units outstanding at
     October 30, 2010?"

…but scatters that information across multiple related tables and mixes in
irrelevant data so that an agent must follow a multi-hop relational path.

Schema overview
---------------
1. rsu_positions
   • One row per block of RSUs that are *outstanding* on a specific date.
   • Key columns: position_id, as_of_date, rsu_type, units

2. rsu_valuations
   • Fair-value per share for a given rsu_type at a given valuation_date.
   • Includes a currency field so we can sprinkle in non-USD distractions.

3. rsu_position_valuation_map
   • M:N join table mapping positions to the valuation entry that applies.

The correct data path for the answer is:
    rsu_positions     (position_id = 1001, as_of_date = 2010-10-30, units = 1265)
          ↓ (join)
    rsu_position_valuation_map   (links 1001 → 501)
          ↓ (join)
    rsu_valuations    (valuation_id = 501, fair_value_per_share = 28.21, USD)

Irrelevant/trap data
-------------------
• Additional RSU positions for other dates (2009, 2011 …).
• Additional valuations for other rsu_types and/or other currencies.
• A *second* valuation for rsu_type = "standard" on an earlier date with a
  different value (27.00) to mislead simplistic logic that ignores the join.

Running
-------
$ python synthetic_db_generator_augmented.py  # creates synthetic_finance.db
$ python synthetic_db_generator_augmented.py --output my_custom.db

The script is idempotent: if the DB exists it is dropped & rebuilt so that
CI pipelines get a deterministic database.
"""
from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path


# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

def _create_schema(con: sqlite3.Connection) -> None:
    cur = con.cursor()
    cur.execute("PRAGMA foreign_keys = ON;")

    # Drop tables if they already exist (for repeatability)
    for tbl in [
        "rsu_position_valuation_map",
        "rsu_positions",
        "rsu_valuations",
    ]:
        cur.execute(f"DROP TABLE IF EXISTS {tbl};")

    # Main tables
    cur.execute(
        """
        CREATE TABLE rsu_positions (
            position_id INTEGER PRIMARY KEY,
            description TEXT NOT NULL,
            as_of_date TEXT NOT NULL,      -- ISO-8601 date string
            rsu_type TEXT NOT NULL,        -- e.g. "standard", "performance"
            units INTEGER NOT NULL         -- number of RSUs outstanding
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE rsu_valuations (
            valuation_id INTEGER PRIMARY KEY,
            rsu_type TEXT NOT NULL,
            valuation_date TEXT NOT NULL,  -- ISO-8601 date
            fair_value_per_share REAL NOT NULL,
            currency TEXT NOT NULL         -- e.g. "USD", "EUR"
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE rsu_position_valuation_map (
            position_id INTEGER NOT NULL,
            valuation_id INTEGER NOT NULL,
            PRIMARY KEY (position_id, valuation_id),
            FOREIGN KEY (position_id) REFERENCES rsu_positions(position_id) ON DELETE CASCADE,
            FOREIGN KEY (valuation_id) REFERENCES rsu_valuations(valuation_id) ON DELETE CASCADE
        );
        """
    )
    con.commit()


# ---------------------------------------------------------------------------
# Populate data
# ---------------------------------------------------------------------------

def _populate_data(con: sqlite3.Connection) -> None:
    cur = con.cursor()

    # --------------------------------------------------------------
    # Valuations (many, only one is actually needed for the answer)
    # --------------------------------------------------------------
    valuations = [
        # valuation_id, rsu_type, valuation_date, fair_value, currency
        (501, "standard", "2010-10-30", 28.21, "USD"),  # ← the correct one
        (502, "standard", "2009-10-31", 22.19, "USD"),
        (503, "standard", "2010-06-01", 27.00, "USD"),   # distractor
        (504, "performance", "2010-10-30", 35.55, "USD"),
        (505, "standard", "2010-10-30", 24.00, "EUR"),    # currency distractor
        (506, "phantom", "2010-10-30", 99.99, "USD"),     # irrelevant type
    ]
    cur.executemany(
        """
        INSERT INTO rsu_valuations
            (valuation_id, rsu_type, valuation_date, fair_value_per_share, currency)
        VALUES (?, ?, ?, ?, ?);
        """,
        valuations,
    )

    # --------------------------------------------------------------
    # RSU positions (again, many entries, only one matters)
    # --------------------------------------------------------------
    positions = [
        # position_id, description, as_of_date, rsu_type, units
        (1001, "restricted stock units outstanding at 2010-10-30", "2010-10-30", "standard", 1265),  # ✓
        (1002, "restricted stock units outstanding at 2009-10-31", "2009-10-31", "standard", 135),
        (1003, "restricted stock units outstanding at 2011-10-29", "2011-10-29", "standard", 1400),
        (1004, "performance RSUs outstanding at 2010-10-30", "2010-10-30", "performance", 250),
        (1005, "phantom RSUs outstanding at 2010-10-30", "2010-10-30", "phantom", 10),
    ]
    cur.executemany(
        """
        INSERT INTO rsu_positions
            (position_id, description, as_of_date, rsu_type, units)
        VALUES (?, ?, ?, ?, ?);
        """,
        positions,
    )

    # --------------------------------------------------------------
    # Mapping positions → valuations (M:N relationship, though in the
    # dataset we mostly have 1:1).  Include some red-herring mappings.
    # --------------------------------------------------------------
    mappings = [
        (1001, 501),  # correct mapping for the answer
        (1001, 503),  # confusing extra mapping (older valuation)
        (1002, 502),
        (1003, 501),  # incorrect date match but same valuation → distractor
        (1004, 504),
        (1005, 506),
        # Attach an EUR valuation to make currency filtering relevant
        (1001, 505),
    ]
    cur.executemany(
        """
        INSERT INTO rsu_position_valuation_map (position_id, valuation_id)
        VALUES (?, ?);
        """,
        mappings,
    )

    con.commit()


# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure folder exists
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    # Re-create the DB each time for determinism
    con = sqlite3.connect(args.output)
    try:
        _create_schema(con)
        _populate_data(con)
    finally:
        con.close()


if __name__ == "__main__":
    main()
