#!/usr/bin/env python3
"""
synthetic_db_generator_augmented.py

This **augmented** generator builds a richer, more realistic SQLite database
that models several kinds of corporate expenses.  The layout purposefully
spreads the information required to answer the task question across multiple
tables so that an agent has to navigate foreign-key relationships instead of
querying a single flat table.

Schema overview
===============
1. expense_category
   • category_id INTEGER PRIMARY KEY
   • category_name TEXT UNIQUE            -- e.g. "Rent Expense", "Utilities" …

2. expense_type
   • type_id INTEGER PRIMARY KEY
   • type_name TEXT UNIQUE               -- e.g. "SG&A", "COGS", "R&D" …

3. expense_records
   • record_id INTEGER PRIMARY KEY
   • category_id INTEGER  -> expense_category(category_id)
   • type_id     INTEGER  -> expense_type(type_id)
   • fiscal_year INTEGER
   • amount_million REAL                  -- numeric amount in millions USD


The data set contains many distracting rows (different categories, years and
expense types) **in addition** to the two rows that are essential for the
question (Rent Expense, SG&A, 2014 & 2015).  This makes simple pattern matching
insufficient and forces an agent to apply filters correctly.

Running this script will overwrite any existing database file at the given
location.
"""

from __future__ import annotations

import argparse
import os
import sqlite3
from pathlib import Path
from typing import List, Tuple

DEFAULT_DB_FILENAME = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# SQL DDL
# ---------------------------------------------------------------------------
DDL_STATEMENTS: List[str] = [
    """
    CREATE TABLE IF NOT EXISTS expense_category (
        category_id   INTEGER PRIMARY KEY AUTOINCREMENT,
        category_name TEXT UNIQUE NOT NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS expense_type (
        type_id   INTEGER PRIMARY KEY AUTOINCREMENT,
        type_name TEXT UNIQUE NOT NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS expense_records (
        record_id     INTEGER PRIMARY KEY AUTOINCREMENT,
        category_id   INTEGER NOT NULL,
        type_id       INTEGER NOT NULL,
        fiscal_year   INTEGER NOT NULL,
        amount_million REAL NOT NULL,
        FOREIGN KEY (category_id) REFERENCES expense_category(category_id),
        FOREIGN KEY (type_id)     REFERENCES expense_type(type_id)
    );
    """,
]

# ---------------------------------------------------------------------------
# Synthetic master data (lookup tables)
# ---------------------------------------------------------------------------
CATEGORIES = [
    "Rent Expense",
    "Utilities",
    "Salaries & Wages",
    "Depreciation",
    "Marketing",
    "Professional Services",
]

EXPENSE_TYPES = [
    "SG&A",
    "COGS",
    "R&D",
]

# ---------------------------------------------------------------------------
# Helper to generate bulk rows for expense_records
# ---------------------------------------------------------------------------

def _generate_expense_rows() -> List[Tuple[str, str, int, float]]:
    """Return list of (category_name, type_name, year, amount) tuples."""
    rows: List[Tuple[str, str, int, float]] = []

    # Noise: random-looking numbers for multiple categories / years / types
    import random
    random.seed(42)

    years = list(range(2012, 2019))
    for cat in CATEGORIES:
        for typ in EXPENSE_TYPES:
            for yr in years:
                # Introduce variability but keep it positive
                base = random.uniform(10, 200)
                variation = random.uniform(-5, 5)
                amount = round(base + variation, 2)
                rows.append((cat, typ, yr, amount))

    # Overwrite with TRUE figures that matter for the task
    # Rent Expense – SG&A – 2014: 59.0  (million)
    # Rent Expense – SG&A – 2015: 83.0  (million)
    # Rent Expense – SG&A – 2016: 109.0 (million)  ← also preserve 2016 for realism
    override = {
        ("Rent Expense", "SG&A", 2014): 59.0,
        ("Rent Expense", "SG&A", 2015): 83.0,
        ("Rent Expense", "SG&A", 2016): 109.0,
    }

    new_rows: List[Tuple[str, str, int, float]] = []
    for cat, typ, yr, amt in rows:
        key = (cat, typ, yr)
        if key in override:
            amt = override[key]
        new_rows.append((cat, typ, yr, amt))

    return new_rows

# ---------------------------------------------------------------------------
# DB Construction
# ---------------------------------------------------------------------------

def build_database(db_path: Path) -> None:
    if db_path.exists():
        db_path.unlink()

    with sqlite3.connect(db_path.as_posix()) as conn:
        cur = conn.cursor()
        for stmt in DDL_STATEMENTS:
            cur.execute(stmt)

        # Insert categories
        cur.executemany(
            "INSERT INTO expense_category (category_name) VALUES (?);",
            [(c,) for c in CATEGORIES],
        )

        # Insert expense types
        cur.executemany(
            "INSERT INTO expense_type (type_name) VALUES (?);",
            [(t,) for t in EXPENSE_TYPES],
        )

        # Map category/type names to their generated IDs for FK insertions
        cur.execute("SELECT category_id, category_name FROM expense_category;")
        cat_map = {name: cid for cid, name in cur.fetchall()}

        cur.execute("SELECT type_id, type_name FROM expense_type;")
        type_map = {name: tid for tid, name in cur.fetchall()}

        # Bulk insert records
        record_rows = _generate_expense_rows()
        param_rows = [
            (cat_map[cat], type_map[typ], year, amount)
            for cat, typ, year, amount in record_rows
        ]
        cur.executemany(
            """
            INSERT INTO expense_records (category_id, type_id, fiscal_year, amount_million)
            VALUES (?, ?, ?, ?);
            """,
            param_rows,
        )

        conn.commit()

# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_FILENAME,
        help="Destination path of the SQLite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.parent != Path('.'):
        os.makedirs(db_path.parent, exist_ok=True)

    build_database(db_path)
    print(f"Augmented synthetic database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
