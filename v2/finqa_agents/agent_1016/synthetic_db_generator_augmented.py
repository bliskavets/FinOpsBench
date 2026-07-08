import argparse
import os
import random
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This augmented generator creates a richer SQLite schema than the minimal one
produced in the earlier step.  The goal is to make the retrieval path toward
the final answer (percentage change in R&D expenses 2015 ➜ 2016) longer and
noisier, while *still* keeping the correct information present and
internally consistent.

Schema Overview
===============
1. departments          (dept_id PK, dept_code TEXT UNIQUE, dept_name TEXT)
2. expense_categories   (cat_id  PK, cat_code TEXT UNIQUE, cat_name TEXT)
3. expenses             (exp_id  PK, year INTEGER, dept_id INTEGER,
                                         cat_id  INTEGER, amount_million REAL,
                                         FOREIGN KEYS ➜ departments, expense_categories)
4. meta_info            (key TEXT PRIMARY KEY, value TEXT)   -- purely a distraction

Retrieval Path for the Correct Answer
-------------------------------------
1. Look-up department id where dept_code == "RD".
2. Look-up category id where cat_code  == "RESEARCH".
3. Query `expenses` for that (dept_id, cat_id) pair in the years 2015 & 2016.
The tool layer (to be implemented in tools_augmented.py) will expose higher-level
helpers that wrap these SQL hops.

Data Population Strategy
========================
*   The R&D (dept_code = "RD") research category (cat_code = "RESEARCH")
    has the canonical amounts drawn from the scenario (2014-2017).
*   Noise is introduced by:
    - Extra departments ("MKT", "OPS", ...)
    - Extra categories  ("CAPEX", "OPERATE", ...)
    - Multiple rows per year for each (dept, category) pair.
*   Random values are used for irrelevant rows but the RNG is seeded so that
    database generation is deterministic.

Running the script multiple times will overwrite the target DB so that test
runs remain reproducible.
"""

RNG_SEED = 42  # deterministic noise
random.seed(RNG_SEED)

# ---------------------------------------------------------------------------
# Table creation helpers
# ---------------------------------------------------------------------------

def create_tables(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.executescript(
        """
        DROP TABLE IF EXISTS expenses;
        DROP TABLE IF EXISTS expense_categories;
        DROP TABLE IF EXISTS departments;
        DROP TABLE IF EXISTS meta_info;

        CREATE TABLE departments (
            dept_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            dept_code TEXT UNIQUE NOT NULL,
            dept_name TEXT NOT NULL
        );

        CREATE TABLE expense_categories (
            cat_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            cat_code  TEXT UNIQUE NOT NULL,
            cat_name  TEXT NOT NULL
        );

        CREATE TABLE expenses (
            exp_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            year      INTEGER NOT NULL,
            dept_id   INTEGER NOT NULL,
            cat_id    INTEGER NOT NULL,
            amount_million REAL NOT NULL,
            FOREIGN KEY (dept_id) REFERENCES departments(dept_id),
            FOREIGN KEY (cat_id)  REFERENCES expense_categories(cat_id)
        );

        -- A distraction table; not actually used in any genuine computation
        CREATE TABLE meta_info (
            key   TEXT PRIMARY KEY,
            value TEXT
        );
        """
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

DEPARTMENTS: List[Tuple[str, str]] = [
    ("RD", "Research & Development"),
    ("MKT", "Marketing"),
    ("OPS", "Operations"),
    ("HR", "Human Resources"),
]

CATEGORIES: List[Tuple[str, str]] = [
    ("RESEARCH", "Research Expense"),
    ("OPERATE", "Operating Expense"),
    ("CAPEX", "Capital Expenditure"),
]

# Canonical R&D research expenses (in millions) extracted from the scenario
CANONICAL_RD_RESEARCH: List[Tuple[int, float]] = [
    (2014, 190.0),  # extra year – not referenced in question but plausible
    (2015, 191.0),
    (2016, 189.0),
    (2017, 201.0),
]


def _insert_reference_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert departments
    cur.executemany(
        "INSERT INTO departments (dept_code, dept_name) VALUES (?, ?);",
        DEPARTMENTS,
    )

    # Insert categories
    cur.executemany(
        "INSERT INTO expense_categories (cat_code, cat_name) VALUES (?, ?);",
        CATEGORIES,
    )

    conn.commit()


def _get_id(cur: sqlite3.Cursor, table: str, code_col: str, code_val: str) -> int:
    cur.execute(f"SELECT rowid FROM {table} WHERE {code_col} = ?;", (code_val,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"Could not find {code_val} in {table}.")
    return int(row[0])


def _insert_expense_rows(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Helper IDs
    rd_dept_id = _get_id(cur, "departments", "dept_code", "RD")
    research_cat_id = _get_id(cur, "expense_categories", "cat_code", "RESEARCH")

    # 1) Insert the *true* R&D research numbers
    cur.executemany(
        """
        INSERT INTO expenses (year, dept_id, cat_id, amount_million)
        VALUES (?, ?, ?, ?);
        """,
        [(yr, rd_dept_id, research_cat_id, amt) for yr, amt in CANONICAL_RD_RESEARCH],
    )

    # 2) Insert lots of noisy data for other departments/categories/years
    all_dept_ids = [
        _get_id(cur, "departments", "dept_code", code) for code, _ in DEPARTMENTS
    ]
    all_cat_ids = [
        _get_id(cur, "expense_categories", "cat_code", code) for code, _ in CATEGORIES
    ]

    years = list(range(2013, 2019))
    noise_rows: List[Tuple[int, int, int, float]] = []

    for yr in years:
        for dept_id in all_dept_ids:
            for cat_id in all_cat_ids:
                # Skip the canonical rows already inserted (RD + RESEARCH for 2014-2017)
                if (
                    dept_id == rd_dept_id
                    and cat_id == research_cat_id
                    and any(yr == cyr for cyr, _ in CANONICAL_RD_RESEARCH)
                ):
                    continue
                # Generate a random but reasonable amount between 50 and 400
                amount = round(random.uniform(50, 400), 1)
                noise_rows.append((yr, dept_id, cat_id, amount))

    cur.executemany(
        "INSERT INTO expenses (year, dept_id, cat_id, amount_million) VALUES (?, ?, ?, ?);",
        noise_rows,
    )

    # Meta-data distraction
    cur.execute(
        "INSERT OR REPLACE INTO meta_info (key, value) VALUES (?, ?);",
        ("db_version", "augmented_v1"),
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance DB (hard version)."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    # Always start from a clean slate for deterministic behaviour
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_tables(conn)
        _insert_reference_data(conn)
        _insert_expense_rows(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
