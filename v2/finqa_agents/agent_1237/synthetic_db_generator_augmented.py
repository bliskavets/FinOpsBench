#!/usr/bin/env python3
"""
synthetic_db_generator_augmented.py

Creates a *richer*, more distracting SQLite database than the minimal
version produced in `synthetic_db_generator.py`.

Schema overview (all amounts in *millions of U.S. dollars*):

    categories(
        id              INTEGER PRIMARY KEY,
        category_name   TEXT UNIQUE NOT NULL
    )

    fiscal_years(
        id              INTEGER PRIMARY KEY,
        year            INTEGER UNIQUE NOT NULL
    )

    financial_items(
        id              INTEGER PRIMARY KEY,
        item_name       TEXT NOT NULL,
        amount_mn       REAL NOT NULL,
        category_id     INTEGER NOT NULL REFERENCES categories(id),
        year_id         INTEGER NOT NULL REFERENCES fiscal_years(id)
    )

Only *one* specific (category, year) combination actually matters for the
benchmark question:

    category  = "reorganization"
    fiscal yr = 2013

Those rows contain the figures taken from the original prompt.  All other rows
are distractors – either other years for the same category (with *different*
amounts) or completely unrelated categories (operating expenses, marketing,
etc.).

You can regenerate the DB via:

    python synthetic_db_generator_augmented.py --output synthetic_finance.db

"""

from __future__ import annotations

import argparse
import random
import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

# -----------------------------------------------------------------------------
# Static source data for the *reorganisation 2013* rows (i.e. the truth).
# -----------------------------------------------------------------------------
TRUTH_ROWS: List[Tuple[str, float]] = [  # (item_name, amount_mn)
    ("labor-related deemed claim", 1733.0),
    (
        "aircraft and facility financing renegotiations and rejections",
        320.0,
    ),
    ("fair value of conversion discount", 218.0),
    ("professional fees", 199.0),
    ("other", 170.0),
    ("total reorganization items net", 2640.0),
]

# Additional irrelevant categories and their example items (label, typical range)
DISTRACTOR_CATEGORIES: Dict[str, List[Tuple[str, Tuple[int, int]]]] = {
    "operating_expenses": [
        ("fuel expense", (4000, 8000)),
        ("aircraft maintenance", (1500, 3000)),
        ("airport handling", (1000, 2000)),
    ],
    "marketing": [
        ("advertising", (200, 600)),
        ("loyalty program spend", (500, 1200)),
    ],
    "general_administration": [
        ("executive compensation", (50, 150)),
        ("it infrastructure", (80, 250)),
    ],
}

# Years to create – includes the relevant 2013 plus several distractor years
YEARS: List[int] = [2011, 2012, 2013, 2014, 2015]


# -----------------------------------------------------------------------------
# Helpers for populating the DB
# -----------------------------------------------------------------------------

def _create_schema(cur: sqlite3.Cursor) -> None:
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS fiscal_years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS financial_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL,
            amount_mn REAL NOT NULL,
            category_id INTEGER NOT NULL,
            year_id INTEGER NOT NULL,
            FOREIGN KEY(category_id) REFERENCES categories(id),
            FOREIGN KEY(year_id) REFERENCES fiscal_years(id)
        );
        """
    )


def _ensure_category(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("INSERT OR IGNORE INTO categories(category_name) VALUES (?)", (name,))
    cur.execute("SELECT id FROM categories WHERE category_name = ?", (name,))
    return cur.fetchone()[0]


def _ensure_year(cur: sqlite3.Cursor, yr: int) -> int:
    cur.execute("INSERT OR IGNORE INTO fiscal_years(year) VALUES (?)", (yr,))
    cur.execute("SELECT id FROM fiscal_years WHERE year = ?", (yr,))
    return cur.fetchone()[0]


def _insert_fin_item(
    cur: sqlite3.Cursor,
    item_name: str,
    amount: float,
    category_id: int,
    year_id: int,
) -> None:
    cur.execute(
        """
        INSERT INTO financial_items(item_name, amount_mn, category_id, year_id)
        VALUES (?, ?, ?, ?)
        """,
        (item_name, amount, category_id, year_id),
    )


# -----------------------------------------------------------------------------
# Main build function
# -----------------------------------------------------------------------------

def build_database(db_path: Path) -> None:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Schema
    _create_schema(cur)

    # 2. Insert *all* fiscal years first
    year_ids: Dict[int, int] = {yr: _ensure_year(cur, yr) for yr in YEARS}

    # 3. Insert categories (including the "reorganization" truth category)
    cat_ids: Dict[str, int] = {}
    cat_ids["reorganization"] = _ensure_category(cur, "reorganization")
    for cat in DISTRACTOR_CATEGORIES.keys():
        cat_ids[cat] = _ensure_category(cur, cat)

    # 4. Populate the TRUE rows for (reorganization, 2013)
    for item_name, amt in TRUTH_ROWS:
        _insert_fin_item(
            cur,
            item_name,
            amt,
            cat_ids["reorganization"],
            year_ids[2013],
        )

    # 5. Populate distractor years for the *same* category with *different* numbers
    for yr in YEARS:
        if yr == 2013:
            continue  # truth already inserted
        for item_name, _ in TRUTH_ROWS:
            # generate a value in the same magnitude but noticeably different
            # (+/- up to 50%) so that naive agents may pick the wrong one.
            base = {
                "professional fees": 150,
                "other": 190,
            }.get(item_name.lower(), random.uniform(100, 2000))
            factor = random.uniform(0.5, 1.5)
            val = round(base * factor, 2)
            _insert_fin_item(
                cur,
                item_name,
                val,
                cat_ids["reorganization"],
                year_ids[yr],
            )

    # 6. Populate completely unrelated categories over all years
    for cat_name, items in DISTRACTOR_CATEGORIES.items():
        for yr in YEARS:
            for item_name, (lo, hi) in items:
                val = round(random.uniform(lo, hi), 2)
                _insert_fin_item(cur, item_name, val, cat_ids[cat_name], year_ids[yr])

    conn.commit()
    conn.close()


# -----------------------------------------------------------------------------
# CLI entry-point
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be written",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    build_database(db_path)
    print(f"Augmented synthetic database created at: {db_path.resolve()}")


if __name__ == "__main__":
    main()
