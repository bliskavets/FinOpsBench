import argparse
import os
import random
import sqlite3
from typing import List, Tuple

"""
Synthetic Finance DB (Augmented Version)
---------------------------------------
This generator builds a richer SQLite database than the minimal one used in the
initial environment.  The augmented schema introduces multiple related tables,
additional (distractor) categories, and miscellaneous yearly adjustment data so
that tool-based reasoning requires following a more explicit relational path.

Schema overview
===============
1. years
   - year INTEGER PRIMARY KEY

2. cash_flow_categories
   - id          INTEGER PRIMARY KEY
   - code        TEXT UNIQUE            e.g. 'operating', 'investing', ...
   - description TEXT                   human-readable label
   - is_core     INTEGER               1 if part of core CF statement, else 0

3. cash_flow_values
   - id           INTEGER PRIMARY KEY
   - year         INTEGER REFERENCES years(year)
   - category_id  INTEGER REFERENCES cash_flow_categories(id)
   - amount       INTEGER              signed USD millions

4. adjustments   (irrelevant to the question but adds noise)
   - id     INTEGER PRIMARY KEY
   - year   INTEGER REFERENCES years(year)
   - note   TEXT
   - impact INTEGER                   signed USD millions

The _core_ categories (is_core = 1) are:
   operating, investing, financing
Only these three categories are required to compute the net change in cash. The
database additionally stores non-core categories such as tax, dividends, and
acquisitions to mislead naïve strategies that simply sum every row.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Data definition helpers
# ---------------------------------------------------------------------------

CORE_CATEGORIES: List[Tuple[str, str]] = [
    ("operating", "Net cash provided by operating activities"),
    ("investing", "Net cash used for investing activities"),
    ("financing", "Net cash provided by financing activities"),
]

DISTRACTOR_CATEGORIES: List[Tuple[str, str]] = [
    ("tax", "Taxes paid / received"),
    ("dividends", "Dividends paid"),
    ("acquisitions", "Cash used for acquisitions"),
]

# Core category amounts for 2002-2004 – identical to the original task
CORE_CF_VALUES = {
    2004: {"operating": 2634, "investing": -2401, "financing": 477},
    2003: {"operating": 3896, "investing": -8387, "financing": 4608},
    2002: {"operating": 2577, "investing": -6600, "financing": 4037},
}

# Years we want in the DB (add a couple extra to create more noise)
ALL_YEARS = list(range(2000, 2006))  # 2000-2005 inclusive


def _insert_core_categories(cur: sqlite3.Cursor) -> None:
    for code, desc in CORE_CATEGORIES:
        cur.execute(
            "INSERT INTO cash_flow_categories(code, description, is_core) VALUES (?, ?, 1);",
            (code, desc),
        )


def _insert_distractor_categories(cur: sqlite3.Cursor) -> None:
    for code, desc in DISTRACTOR_CATEGORIES:
        cur.execute(
            "INSERT INTO cash_flow_categories(code, description, is_core) VALUES (?, ?, 0);",
            (code, desc),
        )


def _id_by_code(cur: sqlite3.Cursor, code: str) -> int:
    cur.execute("SELECT id FROM cash_flow_categories WHERE code = ?;", (code,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"Category code '{code}' not found – programming error.")
    return row[0]


def _insert_years(cur: sqlite3.Cursor) -> None:
    for y in ALL_YEARS:
        cur.execute("INSERT INTO years(year) VALUES (?);", (y,))


def _rand_amount(seed_key: Tuple[int, str]) -> int:
    """Generate a deterministic but pseudo-random amount for distractor data."""
    rnd = random.Random(hash(seed_key) & 0xFFFFFFFF)
    base = rnd.randint(50, 1000)
    sign = -1 if rnd.random() < 0.5 else 1
    return sign * base


def _populate_cash_flow_values(cur: sqlite3.Cursor) -> None:
    # Insert core data for 2002-2004 exactly as in minimal DB
    for year, vals in CORE_CF_VALUES.items():
        for cat_code, amount in vals.items():
            cur.execute(
                "INSERT INTO cash_flow_values(year, category_id, amount) VALUES (?, ?, ?);",
                (year, _id_by_code(cur, cat_code), amount),
            )

    # Fill remaining years (and categories) with noisy data
    for year in ALL_YEARS:
        for cat_code, _ in DISTRACTOR_CATEGORIES:
            amt = _rand_amount((year, cat_code))
            cur.execute(
                "INSERT INTO cash_flow_values(year, category_id, amount) VALUES (?, ?, ?);",
                (year, _id_by_code(cur, cat_code), amt),
            )
        # For core categories in years that lacked real data (e.g., 2000-2001, 2005)
        if year not in CORE_CF_VALUES:
            for cat_code, _ in CORE_CATEGORIES:
                amt = _rand_amount((year, cat_code))
                cur.execute(
                    "INSERT INTO cash_flow_values(year, category_id, amount) VALUES (?, ?, ?);",
                    (year, _id_by_code(cur, cat_code), amt),
                )


def _populate_adjustments(cur: sqlite3.Cursor) -> None:
    notes = [
        "FX translation adjustment",
        "Pension liability adjustment",
        "Deferred revenue reclassification",
    ]
    for year in ALL_YEARS:
        for note in notes:
            impact = _rand_amount((year, note)) // 10  # smaller magnitude
            cur.execute(
                "INSERT INTO adjustments(year, note, impact) VALUES (?, ?, ?);",
                (year, note, impact),
            )


def build_database(db_path: str):
    # Ensure deterministic randomness for reproducibility
    random.seed(42)

    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema creation
    # ------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE years (
            year INTEGER PRIMARY KEY
        );

        CREATE TABLE cash_flow_categories (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            code        TEXT UNIQUE NOT NULL,
            description TEXT,
            is_core     INTEGER NOT NULL CHECK(is_core IN (0,1))
        );

        CREATE TABLE cash_flow_values (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            year         INTEGER NOT NULL,
            category_id  INTEGER NOT NULL,
            amount       INTEGER NOT NULL,
            FOREIGN KEY(year) REFERENCES years(year),
            FOREIGN KEY(category_id) REFERENCES cash_flow_categories(id)
        );

        CREATE TABLE adjustments (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            year   INTEGER NOT NULL,
            note   TEXT,
            impact INTEGER,
            FOREIGN KEY(year) REFERENCES years(year)
        );
        """
    )

    # ------------------------------------------------------------------
    # Data population
    # ------------------------------------------------------------------
    _insert_years(cur)
    _insert_core_categories(cur)
    _insert_distractor_categories(cur)
    _populate_cash_flow_values(cur)
    _populate_adjustments(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
