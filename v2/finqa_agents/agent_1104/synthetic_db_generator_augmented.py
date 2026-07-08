#!/usr/bin/env python3
"""synthetic_db_generator_augmented.py

Builds a *richer* SQLite database for the depreciation-expense environment.
The schema is deliberately split across multiple tables so that an agent must
traverse several joins (via the higher-level tools) in order to recover the
numbers needed for the final answer.

Schema (v2 – augmented)
=======================
    • segments
        id      INTEGER  PRIMARY KEY
        name    TEXT     UNIQUE NOT NULL

    • contract_terms
        segment_id   INTEGER  REFERENCES segments(id)
        term_type    TEXT     NOT NULL                -- e.g., "standard_initial"
        years        INTEGER  NOT NULL

    • depreciation_effects
        segment_id       INTEGER  REFERENCES segments(id)
        adjustment_type  TEXT     NOT NULL            -- "increase_life_1_year", etc.
        expense_change   INTEGER  NOT NULL            -- signed, in millions USD

For the *Electronics and Performance Materials* segment we store an
`expense_change` of **-11** for the adjustment *increase_life_1_year*.  The
absolute value (11) is the annual depreciation number the agent ultimately
needs.  A handful of extra, irrelevant rows are inserted to provide a realistic
amount of noise.
"""

from __future__ import annotations

import argparse
import os
import sqlite3
from pathlib import Path

###############################################################################
# Data to be loaded into the DB
###############################################################################

_SEGMENTS = [
    (1, "Merchant Gases"),
    (2, "Electronics and Performance Materials"),
    (3, "Tonnage Gases"),
    (4, "Equipment and Energy"),
    (5, "Healthcare"),  # completely unrelated – distraction row
]

# Typical contract terms (years) for the *initial* agreement.
_CONTRACT_TERMS = [
    (1, "standard_initial", 15),
    (2, "standard_initial", 10),
    (3, "standard_initial", 20),
    (4, "standard_initial", 7),
    (5, "standard_initial", 5),
]

# Impact on *annual* depreciation expense if useful life is adjusted up or down
# by exactly one year.  Signed numbers: negative → expense decreases.
_DEPRECIATION_EFFECTS = [
    # segment_id,  adjustment_type,            expense_change (mm)
    (1, "increase_life_1_year", -24),
    (1, "decrease_life_1_year", 32),
    (2, "increase_life_1_year", -11),  # <-- the row that matters for the task
    (2, "decrease_life_1_year", 12),
    # The remaining entries are innocuous noise
    (3, "increase_life_1_year", -5),
    (3, "decrease_life_1_year", 6),
    (4, "increase_life_1_year", -2),
    (4, "decrease_life_1_year", 3),
    (5, "increase_life_1_year", -1),
    (5, "decrease_life_1_year", 1),
]

###############################################################################
# Builder logic
###############################################################################

def _ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def build_database(path: str | Path) -> None:
    """(Re)create the SQLite DB at *path* with the augmented schema & data."""
    db_path = Path(path)
    _ensure_parent(db_path)

    if db_path.exists():
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE segments (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE contract_terms (
            segment_id  INTEGER NOT NULL,
            term_type   TEXT    NOT NULL,
            years       INTEGER NOT NULL,
            FOREIGN KEY (segment_id) REFERENCES segments(id)
        );

        CREATE TABLE depreciation_effects (
            segment_id       INTEGER NOT NULL,
            adjustment_type  TEXT    NOT NULL,
            expense_change   INTEGER NOT NULL,
            FOREIGN KEY (segment_id) REFERENCES segments(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Seed data
    # ------------------------------------------------------------------
    cur.executemany("INSERT INTO segments (id, name) VALUES (?, ?)", _SEGMENTS)

    cur.executemany(
        "INSERT INTO contract_terms (segment_id, term_type, years) VALUES (?, ?, ?)",
        _CONTRACT_TERMS,
    )

    cur.executemany(
        "INSERT INTO depreciation_effects (segment_id, adjustment_type, expense_change) VALUES (?, ?, ?)",
        _DEPRECIATION_EFFECTS,
    )

    conn.commit()
    conn.close()

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the *augmented* synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to write the SQLite file (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"[synthetic_db_generator_augmented] Database created at: {args.output}")


if __name__ == "__main__":
    main()