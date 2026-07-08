import argparse
import os
import sqlite3
from typing import List, Tuple

"""
Augmented synthetic database generator.

The original (minimal) database contained a single table with one row per year.  
To make the environment harder for an agent, we now split the information across
multiple related tables, add extra (distractor) categories and additional years.
Only by correctly selecting the two relevant award categories and summing their
values for the requested years can the final answer be derived.

Schema
------
award_categories
    id           INTEGER PRIMARY KEY AUTOINCREMENT
    name         TEXT UNIQUE NOT NULL               -- e.g. "incentive_unit"
    description  TEXT

award_vestings
    id                   INTEGER PRIMARY KEY AUTOINCREMENT
    category_id          INTEGER NOT NULL             -- FK → award_categories.id
    year                 INTEGER NOT NULL
    fair_value_million   REAL    NOT NULL             -- total fair-value vested

Indexes are added to speed up look-ups on (category_id, year).
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _remove_if_exists(path: str):
    if os.path.exists(path):
        os.remove(path)


def _create_schema(cur: sqlite3.Cursor):
    cur.executescript(
        """
        CREATE TABLE award_categories (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT UNIQUE NOT NULL,
            description  TEXT
        );

        CREATE TABLE award_vestings (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id         INTEGER NOT NULL,
            year                INTEGER NOT NULL,
            fair_value_million  REAL    NOT NULL,
            FOREIGN KEY (category_id) REFERENCES award_categories(id)
        );

        CREATE INDEX idx_vestings_cat_year ON award_vestings (category_id, year);
        """
    )


def _populate_tables(cur: sqlite3.Cursor):
    # Relevant award categories that must be combined to reach the answer
    CAT_INCENTIVE = ("incentive_unit", "Incentive / performance unit share awards")
    CAT_RESTRICTED = (
        "restricted_stock",
        "Restricted stock / share unit awards",
    )

    # Distractor award categories
    DISTRACTORS = [
        ("options", "Employee stock-option awards"),
        ("cash_bonus", "Annual / quarterly cash performance bonuses"),
        ("deferred_stock_unit", "Deferred stock units for outside directors"),
    ]

    all_categories: List[Tuple[str, str]] = [CAT_INCENTIVE, CAT_RESTRICTED] + DISTRACTORS

    # Insert categories and keep a mapping from name → id
    cur.executemany(
        "INSERT INTO award_categories (name, description) VALUES (?, ?)", all_categories
    )

    cur.execute("SELECT id, name FROM award_categories")
    cat_id_map = {name: cid for cid, name in cur.fetchall()}

    # Helper for easier row construction
    def row(cat_name: str, yr: int, value: float):
        return (cat_id_map[cat_name], yr, value)

    vesting_rows: List[Tuple[int, int, float]] = []

    # True values that will be needed to answer the question ------------------
    # incentive_unit  + restricted_stock  → totals of 63 (2013) and 55 (2012)
    vesting_rows.extend(
        [
            row("incentive_unit", 2013, 30.0),
            row("restricted_stock", 2013, 33.0),
            row("incentive_unit", 2012, 25.0),
            row("restricted_stock", 2012, 30.0),
            row("incentive_unit", 2011, 24.0),  # not needed but keeps continuity
            row("restricted_stock", 2011, 28.0),
        ]
    )

    # Distractor data: other categories and other years -----------------------
    # Options category
    vesting_rows.extend(
        [
            row("options", 2013, 9.0),
            row("options", 2012, 7.0),
            row("options", 2011, 4.0),
            row("options", 2014, 10.0),
        ]
    )
    # Cash bonus category (values deliberately large to mislead)
    vesting_rows.extend(
        [
            row("cash_bonus", 2013, 140.0),
            row("cash_bonus", 2012, 130.0),
            row("cash_bonus", 2011, 120.0),
        ]
    )
    # Deferred stock units
    vesting_rows.extend(
        [
            row("deferred_stock_unit", 2013, 5.0),
            row("deferred_stock_unit", 2012, 4.0),
            row("deferred_stock_unit", 2011, 3.5),
        ]
    )

    cur.executemany(
        "INSERT INTO award_vestings (category_id, year, fair_value_million) VALUES (?,?,?)",
        vesting_rows,
    )


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def create_augmented_database(db_path: str):
    _remove_if_exists(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _populate_tables(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be created",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
