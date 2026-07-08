#!/usr/bin/env python
"""
synthetic_db_generator_augmented.py  (Step 5)
================================================
Creates a *richer* SQLite database that contains the information required to
answer the question

    "What is the difference between the statutory tax rate and the effective
    tax rate for international operations in 2018?"

…while at the same time adding *noise* and an additional indirection layer so
that solving the task requires several reasoning hops.

Schema (augmented version)
-------------------------
    Table: categories
        id           INTEGER PRIMARY KEY AUTOINCREMENT
        name         TEXT UNIQUE NOT NULL              -- e.g. "international_operations"
        description  TEXT                               -- free-text helper

    Table: quarterly_adjustments
        id           INTEGER PRIMARY KEY AUTOINCREMENT
        year         INTEGER  NOT NULL                -- fiscal year (YYYY)
        quarter      INTEGER  NOT NULL CHECK (quarter BETWEEN 1 AND 4)
        category_id  INTEGER  NOT NULL                -- FK -> categories(id)
        amount       REAL     NOT NULL                -- signed value for the quarter

    -- Additional distraction table not required for the answer – left empty
    Table: currency_rates
        day          TEXT
        currency     TEXT
        rate         REAL

Populated Data
--------------
Only the rows that relate to *international_operations* for 2016-2018 are
necessary to obtain the correct answer (sum of the four quarters for 2018
⇢ **–7.3**).  However, we also inject several *irrelevant* categories and
random-looking data so that an agent has to figure out which category matters.

Usage
-----
    python synthetic_db_generator_augmented.py  --output synthetic_finance.db
"""
from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# Hard-coded datasets
# ---------------------------------------------------------------------------

# 1. Categories we will create.
CATEGORY_NAMES: List[str] = [
    "international_operations",          # <-- the only category that matters
    "nondeductible_expenses",
    "state_income_taxes",
    "valuation_allowances",
    "uncertain_tax_positions",
    "share_based_compensation",
    "tax_reform_impact",
    "loss_on_disposition",
    "other_misc",
]

# 2. Quarterly data for *international_operations*.
#    The four quarters must sum up to the annual adjustment values that were
#    given in the original markdown table.
INTL_OPS_QUARTERS: Dict[int, List[float]] = {
    # year : [Q1, Q2, Q3, Q4]
    2018: [-1.8, -2.0, -1.5, -2.0],   #  ➜ -7.3
    2017: [-7.1, -8.0, -7.6, -7.6],   #  ➜ -30.3
    2016: [-3.0, -3.0, -3.0, -3.2],   #  ➜ -12.2
}

# 3. Noise generator for the *other* categories – deterministic pseudo-random
#    numbers so that the script is fully reproducible.
def _generate_noise_amount(year: int, quarter: int, category: str) -> float:
    # Very simple deterministic formula
    base = hash((year, quarter, category)) % 500  # 0 … 499
    sign = -1 if (base % 2) else 1                # flip sign every other row
    return round(sign * (base / 100.0), 1)        # resolution 0.1

# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS categories (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL,
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS quarterly_adjustments (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            year        INTEGER NOT NULL,
            quarter     INTEGER NOT NULL CHECK (quarter BETWEEN 1 AND 4),
            category_id INTEGER NOT NULL,
            amount      REAL    NOT NULL,
            FOREIGN KEY (category_id) REFERENCES categories(id)
        );
        """
    )

    # Irrelevant distraction table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS currency_rates (
            day       TEXT,
            currency  TEXT,
            rate      REAL
        );
        """
    )
    conn.commit()


def insert_categories(conn: sqlite3.Connection) -> Dict[str, int]:
    """Insert all category names and return a mapping from name -> row ID."""
    cur = conn.cursor()
    mapping: Dict[str, int] = {}
    for name in CATEGORY_NAMES:
        cur.execute(
            "INSERT OR IGNORE INTO categories (name, description) VALUES (?, ?)",
            (name, f"Synthetic category '{name}'."),
        )
    conn.commit()

    # Fetch IDs
    cur.execute("SELECT id, name FROM categories")
    for cid, cname in cur.fetchall():
        mapping[cname] = cid
    return mapping


def insert_quarterly_data(conn: sqlite3.Connection, cat_id_map: Dict[str, int]):
    cur = conn.cursor()

    # -------------- 2a. Insert *international_operations* --------------
    intl_id = cat_id_map["international_operations"]
    rows: List[Tuple[int, int, int, float]] = []
    for year, quarters in INTL_OPS_QUARTERS.items():
        for q, amount in enumerate(quarters, start=1):
            rows.append((year, q, intl_id, amount))

    # -------------- 2b. Insert noise for every other category --------------
    for cat_name in CATEGORY_NAMES:
        if cat_name == "international_operations":
            continue
        cid = cat_id_map[cat_name]
        for year in (2016, 2017, 2018):
            for q in range(1, 5):
                amount = _generate_noise_amount(year, q, cat_name)
                rows.append((year, q, cid, amount))

    # Bulk insert
    cur.executemany(
        """
        INSERT INTO quarterly_adjustments (year, quarter, category_id, amount)
        VALUES (?, ?, ?, ?)
        """,
        rows,
    )
    conn.commit()

# ---------------------------------------------------------------------------
# Main routine
# ---------------------------------------------------------------------------

def build_database(db_path: Path):
    # Ensure parent directory exists so that sqlite can create the file.
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()  # start fresh each time for reproducibility

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        cat_id_map = insert_categories(conn)
        insert_quarterly_data(conn, cat_id_map)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(Path(args.output))
