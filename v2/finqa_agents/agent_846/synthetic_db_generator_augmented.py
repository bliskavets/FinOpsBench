#!/usr/bin/env python3
"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates an *augmented* SQLite database that is deliberately more complex than
its minimal predecessor.  The schema now involves multiple tables and extra
rows so that an agent must perform additional reasoning hops (e.g., joins,
filtering by year) to obtain the numbers required by the question

    For pension expense, does a .5% (0.5 %) decrease in discount rate have a
    greater impact than a .5% (0.5 %) decrease in expected long-term return on
    assets?

Schema overview
===============
1. assumption_categories
   id              INTEGER  PK
   category_name   TEXT     UNIQUE NOT NULL        -- e.g. "Discount rate"

2. assumption_changes
   id                  INTEGER  PK
   change_description   TEXT     UNIQUE NOT NULL    -- e.g. ".5% decrease …"
   category_id          INTEGER  NOT NULL REFERENCES assumption_categories(id)

3. pension_expense_impacts
   id                      INTEGER  PK
   assumption_change_id    INTEGER  NOT NULL REFERENCES assumption_changes(id)
   fiscal_year             INTEGER  NOT NULL         -- e.g. 2015
   impact_millions         REAL     NOT NULL         -- signed value ( + / – )

Data population strategy
========================
* All rows necessary to answer the target question are included (2015, 0.5 %
  decrease in discount rate → +18; 0.5 % decrease in expected long-term return
  on assets → +22).
* Additional *distractor* rows are seeded:
    - More assumption changes (other percentages; opposite directions).
    - Data for an earlier fiscal year (2014) so that the agent must pick the
      right period.
    - A few completely unrelated categories (e.g., mortality updates).

By default the database is written to ``synthetic_finance.db`` unless a
custom path is supplied via the ``--output`` CLI flag.
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path
from typing import Dict, List

# ---------------------------------------------------------------------------
# Hard-coded seed data (augmented)
# ---------------------------------------------------------------------------

CATEGORIES: List[str] = [
    "Discount rate",
    "Expected return on assets",
    "Compensation rate",
    "Demographic / Mortality",
]

#   description                                   category          2015  2014
CHANGE_ROWS: List[Dict] = [
    # --- Focus assumptions needed for the question ---
    {
        "desc": ".5% decrease in discount rate",
        "cat": "Discount rate",
        "impacts": {2015: 18.0, 2014: 16.0},
    },
    {
        "desc": ".5% decrease in expected long-term return on assets",
        "cat": "Expected return on assets",
        "impacts": {2015: 22.0, 2014: 19.0},
    },
    # --- Additional distractors (same categories, different directions/levels) ---
    {
        "desc": ".5% increase in discount rate",
        "cat": "Discount rate",
        "impacts": {2015: -17.0, 2014: -15.5},
    },
    {
        "desc": "1.0% decrease in discount rate",
        "cat": "Discount rate",
        "impacts": {2015: 35.0, 2014: 31.0},
    },
    {
        "desc": ".5% increase in expected long-term return on assets",
        "cat": "Expected return on assets",
        "impacts": {2015: -23.0, 2014: -20.0},
    },
    # --- Compensation rate examples ---
    {
        "desc": ".5% increase in compensation rate",
        "cat": "Compensation rate",
        "impacts": {2015: 2.0, 2014: 1.8},
    },
    {
        "desc": "1.0% increase in compensation rate",
        "cat": "Compensation rate",
        "impacts": {2015: 4.1, 2014: 3.7},
    },
    # --- A demographic change completely unrelated to discount / return ---
    {
        "desc": "Mortality improvement scale update",
        "cat": "Demographic / Mortality",
        "impacts": {2015: 7.5, 2014: 6.9},
    },
]


# ---------------------------------------------------------------------------
# DB creation helpers
# ---------------------------------------------------------------------------

def _create_schema(cur: sqlite3.Cursor) -> None:
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE assumption_categories (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name  TEXT UNIQUE NOT NULL
        );

        CREATE TABLE assumption_changes (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            change_description TEXT UNIQUE NOT NULL,
            category_id        INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES assumption_categories(id)
        );

        CREATE TABLE pension_expense_impacts (
            id                   INTEGER PRIMARY KEY AUTOINCREMENT,
            assumption_change_id INTEGER NOT NULL,
            fiscal_year          INTEGER NOT NULL,
            impact_millions      REAL    NOT NULL,
            FOREIGN KEY (assumption_change_id) REFERENCES assumption_changes(id)
        );
        """
    )


def _populate_data(cur: sqlite3.Cursor) -> None:
    # 1. Insert categories and build a lookup map.
    cat_name_to_id: Dict[str, int] = {}
    for cat_name in CATEGORIES:
        cur.execute(
            "INSERT INTO assumption_categories (category_name) VALUES (?);",
            (cat_name,),
        )
        cat_name_to_id[cat_name] = cur.lastrowid

    # 2. Insert assumption_changes rows & impacts for multiple fiscal years.
    for row in CHANGE_ROWS:
        cur.execute(
            """
            INSERT INTO assumption_changes (change_description, category_id)
            VALUES (?, ?);
            """,
            (row["desc"], cat_name_to_id[row["cat"]]),
        )
        change_id = cur.lastrowid

        # impacts
        for year, impact in row["impacts"].items():
            cur.execute(
                """
                INSERT INTO pension_expense_impacts
                      (assumption_change_id, fiscal_year, impact_millions)
                VALUES (?, ?, ?);
                """,
                (change_id, year, impact),
            )


# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def create_augmented_db(path: Path) -> None:
    if path.exists():
        path.unlink()  # start fresh each time

    conn = sqlite3.connect(str(path))
    cur = conn.cursor()

    _create_schema(cur)
    _populate_data(cur)

    conn.commit()
    conn.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite database will be written",
    )
    args = parser.parse_args()

    dest = Path(args.output)
    create_augmented_db(dest)
    print(f"Augmented synthetic finance DB created at {dest.resolve()}")


if __name__ == "__main__":
    main()
