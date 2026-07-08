import argparse
import os
import sqlite3
from typing import Dict, Any

"""
This *augmented* DB generator purposefully makes the schema more granular and
introduces a number of distracting tables/rows so that the agent has to
navigate a longer path (multiple JOINs or several tool calls) to recover the
same information that the compact version provided directly.

Schema overview (all amounts expressed in millions of USD unless noted):

1. years
   id          INTEGER  PK
   fiscal_year INTEGER  UNIQUE NOT NULL            -- e.g. 2013

2. categories
   id          INTEGER  PK
   name        TEXT     UNIQUE NOT NULL            -- e.g. "deferred_acquisition_payments"
   is_core     INTEGER  DEFAULT 0                  -- flag to mark rows that truly matter

3. payments
   id          INTEGER  PK
   year_id     INTEGER  FK -> years(id)
   category_id INTEGER  FK -> categories(id)
   amount      REAL     NOT NULL
   note        TEXT                               -- free-form description / distraction

4. adjustments
   id          INTEGER  PK
   year_id     INTEGER  FK -> years(id)
   adjustment_type TEXT                           -- only one is truly relevant: "cash_compensation_expense"
   amount      REAL     NOT NULL                  -- negative numbers allowed

5. ledger_metadata       -- PURE NOISE / DISTRACTION
   id          INTEGER PK
   created_at  TEXT
   created_by  TEXT
   comments    TEXT

Only tables (1)-(4) are required for the correct answer, yet (5) is added to
increase DB size and potential search space.
"""

# ---------------------------------------------------------------------------
# Canonical data used to populate the DB (subset is relevant, the rest is noise)
# ---------------------------------------------------------------------------
CORE_DATA: Dict[int, Dict[str, float]] = {
    2013: {
        "deferred_acquisition_payments": 26.0,
        "redeemable_noncontrolling_interests_and_call_options": 20.5,
        "total_contingent_acquisition_payments": 46.5,
        "cash_compensation_expense": -0.7,
        "total": 45.8,
    },
    2014: {
        "deferred_acquisition_payments": 12.4,
        "redeemable_noncontrolling_interests_and_call_options": 43.8,
        "total_contingent_acquisition_payments": 56.2,
        "cash_compensation_expense": -0.6,
        "total": 55.6,
    },
    2015: {
        "deferred_acquisition_payments": 9.7,
        "redeemable_noncontrolling_interests_and_call_options": 32.9,
        "total_contingent_acquisition_payments": 42.6,
        "cash_compensation_expense": -0.8,
        "total": 41.8,
    },
    2016: {
        "deferred_acquisition_payments": 46.4,
        "redeemable_noncontrolling_interests_and_call_options": 5.7,
        "total_contingent_acquisition_payments": 52.1,
        "cash_compensation_expense": -0.2,
        "total": 51.9,
    },
    2017: {
        "deferred_acquisition_payments": 18.9,
        "redeemable_noncontrolling_interests_and_call_options": 2.2,
        "total_contingent_acquisition_payments": 21.1,
        "cash_compensation_expense": 0.0,
        "total": 21.1,
    },
    9999: {  # thereafter bucket
        "deferred_acquisition_payments": 2.0,
        "redeemable_noncontrolling_interests_and_call_options": 10.6,
        "total_contingent_acquisition_payments": 12.6,
        "cash_compensation_expense": 0.0,
        "total": 12.6,
    },
}

# Extra noise categories (financial items unrelated to the question)
NOISE_CATEGORIES = [
    "stock_based_compensation",
    "goodwill_impairment",
    "fx_translation_loss",
    "interest_expense",
]

# Random numbers for noise rows – they must not accidentally influence the answer
NOISE_VALUES_BY_YEAR: Dict[int, Dict[str, float]] = {}
import random
random.seed(42)
for yr in CORE_DATA.keys():
    yearly_noise: Dict[str, float] = {}
    for cat in NOISE_CATEGORIES:
        # generate a random magnitude that is *not* zero, but irrelevant.
        yearly_noise[cat] = round(random.uniform(1.0, 150.0), 1)
    NOISE_VALUES_BY_YEAR[yr] = yearly_noise

# ---------------------------------------------------------------------------
# Database creation helpers
# ---------------------------------------------------------------------------

def _create_schema(cur: sqlite3.Cursor):
    cur.execute(
        """
        CREATE TABLE years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL UNIQUE
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            is_core INTEGER DEFAULT 0 CHECK (is_core IN (0,1))
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            note TEXT,
            FOREIGN KEY(year_id) REFERENCES years(id),
            FOREIGN KEY(category_id) REFERENCES categories(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE adjustments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id INTEGER NOT NULL,
            adjustment_type TEXT NOT NULL,
            amount REAL NOT NULL,
            FOREIGN KEY(year_id) REFERENCES years(id)
        )
        """
    )

    # a totally irrelevant metadata table
    cur.execute(
        """
        CREATE TABLE ledger_metadata (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT,
            created_by TEXT,
            comments TEXT
        )
        """
    )


def _populate_years(cur: sqlite3.Cursor, years):
    for yr in years:
        cur.execute(
            "INSERT INTO years (fiscal_year) VALUES (?)", (yr,)
        )


def _populate_categories(cur: sqlite3.Cursor):
    core_cats = set()
    for yearly in CORE_DATA.values():
        core_cats.update(yearly.keys())
    for cat in core_cats:
        cur.execute(
            "INSERT INTO categories (name, is_core) VALUES (?, 1)", (cat,)
        )
    # noise cats
    for cat in NOISE_CATEGORIES:
        # if a noise cat happens to overlap, skip
        cur.execute(
            "INSERT OR IGNORE INTO categories (name, is_core) VALUES (?, 0)", (cat,)
        )


def _get_year_id(cur: sqlite3.Cursor, year: int) -> int:
    cur.execute("SELECT id FROM years WHERE fiscal_year = ?", (year,))
    return cur.fetchone()[0]


def _get_category_id(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("SELECT id FROM categories WHERE name = ?", (name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Category '{name}' not found in DB (should never happen)")
    return row[0]


def _populate_payments_and_adjustments(cur: sqlite3.Cursor):
    # insert core data
    for year, cat_amounts in CORE_DATA.items():
        year_id = _get_year_id(cur, year)
        for category, amount in cat_amounts.items():
            # special handling: items that are conceptually "adjustments" go into the
            # adjustments table instead of payments.
            if category == "cash_compensation_expense":
                cur.execute(
                    "INSERT INTO adjustments (year_id, adjustment_type, amount) VALUES (?,?,?)",
                    (year_id, category, amount),
                )
            else:
                cat_id = _get_category_id(cur, category)
                cur.execute(
                    "INSERT INTO payments (year_id, category_id, amount, note) VALUES (?,?,?,?)",
                    (year_id, cat_id, amount, "core figure"),
                )
        # insert noise categories for that year
        for category, amount in NOISE_VALUES_BY_YEAR[year].items():
            cat_id = _get_category_id(cur, category)
            cur.execute(
                "INSERT INTO payments (year_id, category_id, amount, note) VALUES (?,?,?,?)",
                (year_id, cat_id, amount, "noise - immaterial"),
            )

    # populate ledger_metadata with dummy rows (pure noise)
    cur.execute(
        "INSERT INTO ledger_metadata (created_at, created_by, comments) VALUES (datetime('now'), 'system', 'initial load')"
    )


def create_augmented_db(output_path: str):
    # ensure clean build
    if os.path.exists(output_path):
        os.remove(output_path)

    conn = sqlite3.connect(output_path)
    cur = conn.cursor()

    _create_schema(cur)
    _populate_years(cur, CORE_DATA.keys())
    _populate_categories(cur)
    _populate_payments_and_adjustments(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite file will be created/replaced",
    )
    args = parser.parse_args()
    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
