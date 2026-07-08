#!/usr/bin/env python3
"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a *richer* SQLite database than the minimal one produced in
`synthetic_db_generator.py`.  The augmented schema deliberately spreads the
information needed to answer the question across multiple related tables and
adds extra, irrelevant data so that tool-using agents must identify the correct
path to the answer.

Schema overview
===============
1. categories
   Holds high-level groupings such as **Contractual Obligations**.

2. obligation_types
   Specific obligation names that belong to a category
   (e.g., *lease obligations*, *long-term debt* …).

3. obligation_amounts
   Stores *one row per (type, fiscal year, bucket)* so that the agent needs an
   additional hop to obtain totals.

Only the 2008 rows are strictly required for the task, but we create 2007 and
2009 data plus some distracting categories/types to make the environment more
realistic and harder.
"""
import argparse
import random
import sqlite3
from pathlib import Path
from typing import Dict, List

# ---------------------------------------------------------------------------
# Deterministic pseudo-randomness for repeatable builds
# ---------------------------------------------------------------------------
RNG = random.Random(42)

# ---------------------------------------------------------------------------
# Static reference data taken from the scenario (all figures in millions USD)
# ---------------------------------------------------------------------------
BUCKETS = [
    "total",
    "less_than_1_year",
    "1_3_years",
    "3_5_years",
    "after_5_years",
]

CONTRACTUAL_DATA_FY2008: Dict[str, Dict[str, float]] = {
    "long-term debt": {
        "total": 3531.4,
        "less_than_1_year": 15.4,
        "1_3_years": 521.6,
        "3_5_years": 751.8,
        "after_5_years": 2242.6,
    },
    "lease obligations": {
        "total": 514.9,
        "less_than_1_year": 89.2,
        "1_3_years": 148.1,
        "3_5_years": 106.9,
        "after_5_years": 170.7,
    },
    "purchase obligations": {
        "total": 1199.6,
        "less_than_1_year": 1078.6,
        "1_3_years": 104.0,
        "3_5_years": 16.3,
        "after_5_years": 0.7,
    },
    # “total” aggregates all contractual obligations at the end of FY2008
    "total": {
        "total": 5245.9,
        "less_than_1_year": 1183.2,
        "1_3_years": 773.7,
        "3_5_years": 875.0,
        "after_5_years": 2414.0,
    },
}

# Add a couple of throw-away types that are irrelevant to the question
DISTRACTION_TYPES = [
    ("interest payments", "Contractual Obligations"),
    ("maintenance capex", "Other Commitments"),
]

# Fiscal years we will generate rows for → FY2007, FY2008 (real), FY2009
FISCAL_YEARS: List[int] = [2007, 2008, 2009]

# ---------------------------------------------------------------------------
# SQLite schema DDL
# ---------------------------------------------------------------------------
SCHEMA_SQL = """
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS categories (
    category_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS obligation_types (
    type_id INTEGER PRIMARY KEY AUTOINCREMENT,
    category_id INTEGER NOT NULL,
    name TEXT NOT NULL UNIQUE,
    FOREIGN KEY (category_id) REFERENCES categories(category_id)
);

CREATE TABLE IF NOT EXISTS obligation_amounts (
    amount_id INTEGER PRIMARY KEY AUTOINCREMENT,
    type_id INTEGER NOT NULL,
    fiscal_year INTEGER NOT NULL,
    bucket TEXT NOT NULL,
    amount REAL NOT NULL,
    FOREIGN KEY (type_id) REFERENCES obligation_types(type_id)
);
"""


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _insert_categories(cur):
    categories = [
        "Contractual Obligations",
        "Other Commitments",
        "Off-Balance Guarantees",  # extra distraction
    ]
    cur.executemany("INSERT OR IGNORE INTO categories(name) VALUES (?)", [(c,) for c in categories])


def _get_category_id(cur, name: str) -> int:
    row = cur.execute("SELECT category_id FROM categories WHERE name = ?", (name,)).fetchone()
    assert row, f"Category '{name}' missing in DB build step."
    return row[0]


def _insert_obligation_types(cur):
    # Core obligation types from the scenario all go into the Contractual category
    contractual_types = list(CONTRACTUAL_DATA_FY2008.keys())

    # Add distraction types with their associated categories
    extra_types = DISTRACTION_TYPES

    for t_name in contractual_types:
        cur.execute(
            "INSERT OR IGNORE INTO obligation_types(name, category_id) VALUES (?, ?)",
            (
                t_name,
                _get_category_id(cur, "Contractual Obligations"),
            ),
        )

    for t_name, cat_name in extra_types:
        cur.execute(
            "INSERT OR IGNORE INTO obligation_types(name, category_id) VALUES (?, ?)",
            (t_name, _get_category_id(cur, cat_name)),
        )


def _random_amount(base: float) -> float:
    """Return a pseudo-random amount around the *base* for dummy data rows."""
    delta = base * 0.15  # ±15 %
    return round(RNG.uniform(base - delta, base + delta), 1)


def _insert_amounts(cur):
    # Build a dict mapping obligation type to its DB id for quick reference
    type_id_map = {
        name: tid
        for tid, name in cur.execute("SELECT type_id, name FROM obligation_types").fetchall()
    }

    # ---------- FY2008 (real data that matters) ----------
    for o_type, bucket_map in CONTRACTUAL_DATA_FY2008.items():
        tid = type_id_map[o_type]
        for bucket, amount in bucket_map.items():
            cur.execute(
                """
                INSERT INTO obligation_amounts(type_id, fiscal_year, bucket, amount)
                VALUES (?, 2008, ?, ?)
                """,
                (tid, bucket, amount),
            )

    # ---------- FY2007 & FY2009 (noise) ----------
    noisy_types = list(type_id_map.keys())
    for year in (2007, 2009):
        for o_type in noisy_types:
            tid = type_id_map[o_type]
            # Use the 2008 total as anchor if available else pick 500
            base_total = CONTRACTUAL_DATA_FY2008.get(o_type, {}).get("total", 500.0)
            for bucket in BUCKETS:
                if bucket == "total":
                    amount = _random_amount(base_total)
                else:
                    amount = round(_random_amount(base_total / 5), 1)
                cur.execute(
                    "INSERT INTO obligation_amounts(type_id, fiscal_year, bucket, amount) VALUES (?,?,?,?)",
                    (tid, year, bucket, amount),
                )


# ---------------------------------------------------------------------------
# Main build function
# ---------------------------------------------------------------------------

def build_database(db_path: str):
    db_file = Path(db_path)
    if db_file.exists():
        db_file.unlink()  # always produce a fresh DB for determinism

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.executescript(SCHEMA_SQL)

    _insert_categories(cur)
    _insert_obligation_types(cur)
    _insert_amounts(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic database written to: {args.output}")


if __name__ == "__main__":
    main()
