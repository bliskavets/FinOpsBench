"""synthetic_db_generator_augmented.py
--------------------------------------------------------------------
Creates an *augmented* SQLite database that models several employee
benefit plans and their yearly expenses.  The schema is intentionally
richer than strictly necessary for the target question so that an agent
must navigate multiple tables (and potentially misleading data) to
arrive at the correct answer.

Schema overview
===============
1. plans
   • plan_id        – surrogate integer PK
   • name           – human-readable plan name (UNIQUE)
   • category       – text label (e.g. "defined-contribution")
   • currency       – ISO currency code (we keep everything in USD but
                      include the column for realism)
   • notes          – free-form text

2. plan_expenses
   • plan_id        – FK to plans.plan_id
   • year           – calendar year of the expense
   • amount_million – numeric amount *in millions* of currency units

Only a subset of the data (plan_id = 1, years 2008-2010) is required to
answer the question, but we add additional plans, years and random
values to increase the search space.
"""
from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

###############################################################################
# Helper utilities
###############################################################################

# A deterministic list of dummy plans to populate the DB with.  The very first
# entry (plan_id = 1) corresponds to the *supplemental savings plan* that the
# question refers to.

_PLAN_ROWS: List[Tuple[int, str, str, str, str]] = [
    # plan_id,                name,                            category,               currency, notes
    (1, "Supplemental Savings Plan", "supplemental",              "USD",    "Benefits above statutory limits"),
    (2, "Defined Contribution 401(k) Plan", "defined_contribution", "USD",    "Standard employee 401(k)"),
    (3, "Non-Qualified Deferred Comp Plan", "non_qualified",       "USD",    "High-earner deferrals"),
    (4, "Members' Recognition & Retention Plan", "legacy",         "USD",    "COMEX division members"),
    (5, "Deferred Compensation Plan", "deferred_comp",             "USD",    "Elective deferrals by officers"),
]

# Expense figures (amount_million) for each plan/year.  The ground-truth rows
# required by the task are the first three (plan_id = 1, years 2008-2010).
# Additional decoy data is included afterwards.

_EXPENSE_ROWS: List[Tuple[int, int, float]] = [
    # plan_id, year, amount_million  <-- *** ground-truth rows ***
    (1, 2008, 1.3),
    (1, 2009, 0.7),
    (1, 2010, 0.9),

    # Supplemental plan – extra years (decoys)
    (1, 2011, 1.0),
    (1, 2012, 1.05),

    # Defined Contribution Plan (irrelevant to the question)
    (2, 2008, 5.8),
    (2, 2009, 5.2),
    (2, 2010, 6.3),

    # Non-Qualified Plan
    (3, 2009, 23.4),
    (3, 2010, 28.8),

    # MRRP – multiple years
    (4, 2008, 0.8),
    (4, 2009, 0.8),
    (4, 2010, 0.8),

    # Deferred Compensation Plan – some random numbers
    (5, 2008, 2.1),
    (5, 2009, 2.3),
    (5, 2010, 2.5),
]

###############################################################################
# Core DB builder
###############################################################################

def build_database(db_path: Path):
    """Create / overwrite an SQLite file at *db_path* with the augmented schema
    and seed data defined above.
    """
    # Remove any existing file to start fresh (idempotent behaviour).
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1. Schema definition
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE plans (
            plan_id   INTEGER PRIMARY KEY,
            name      TEXT    NOT NULL UNIQUE,
            category  TEXT    NOT NULL,
            currency  TEXT    NOT NULL,
            notes     TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE plan_expenses (
            plan_id         INTEGER NOT NULL,
            year            INTEGER NOT NULL,
            amount_million  REAL    NOT NULL,
            FOREIGN KEY (plan_id) REFERENCES plans(plan_id),
            PRIMARY KEY (plan_id, year)
        );
        """
    )

    # ------------------------------------------------------------------
    # 2. Seed data
    # ------------------------------------------------------------------
    cur.executemany(
        "INSERT INTO plans (plan_id, name, category, currency, notes) VALUES (?, ?, ?, ?, ?);",
        _PLAN_ROWS,
    )

    cur.executemany(
        "INSERT INTO plan_expenses (plan_id, year, amount_million) VALUES (?, ?, ?);",
        _EXPENSE_ROWS,
    )

    conn.commit()
    conn.close()

###############################################################################
# CLI entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="File path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
