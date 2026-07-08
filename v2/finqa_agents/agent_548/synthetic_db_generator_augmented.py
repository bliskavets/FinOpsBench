#!/usr/bin/env python3
"""synthetic_db_generator_augmented.py (FIXED)

Creates a *richer* SQLite database that contains the same core information
needed to calculate the percentage of 2009 lease payments, but spreads the
facts over several related tables and sprinkles in distracting/irrelevant
records.  The schema is intentionally more complex than the minimal version
so that an agent has to perform additional hops (or use higher-level helper
functions) to arrive at the answer.
"""

import argparse
import os
import sqlite3
from typing import Dict

# ---------------------------------------------------------------------------
#  Hard-coded data taken from the disclosure (plus some noise rows)
# ---------------------------------------------------------------------------

OPERATING_DATA = {
    "2009": 657,
    "2010": 614,
    "2011": 580,
    "2012": 465,
    "2013": 389,
    "later years": 3204,
}

CAPITAL_DATA = {
    "2009": 188,
    "2010": 168,
    "2011": 178,
    "2012": 122,
    "2013": 152,
    "later years": 1090,
}

TOTAL_MINIMUM_OPERATING = 5909
TOTAL_MINIMUM_CAPITAL = 1898
CAPITAL_INTEREST = 628
CAPITAL_PRESENT_VALUE = 1270

# Irrelevant noise years (distractors)
NOISE_YEARS = {
    "2007": (600, 150),  # (operating, capital)
    "2008": (625, 160),
}

# ---------------------------------------------------------------------------
#  Schema helpers
# ---------------------------------------------------------------------------

def _create_schema(cur: sqlite3.Cursor):
    cur.execute(
        """
        CREATE TABLE lease_categories (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE lease_years (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            year_label  TEXT UNIQUE NOT NULL,
            year_order  INTEGER NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE lease_amounts (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id      INTEGER NOT NULL REFERENCES lease_years(id),
            category_id  INTEGER NOT NULL REFERENCES lease_categories(id),
            amount_type  TEXT NOT NULL,                 -- "minimum", "interest", "present_value"
            amount_value REAL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE lease_aggregates (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            description  TEXT UNIQUE NOT NULL,
            amount_value REAL NOT NULL
        );
        """
    )

    # Totally irrelevant table – distraction for the agent
    cur.execute(
        """
        CREATE TABLE misc_expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            expense_label TEXT,
            amount REAL
        );
        """
    )


# ---------------------------------------------------------------------------
#  Data-population helpers
# ---------------------------------------------------------------------------

def _insert_categories(cur: sqlite3.Cursor) -> Dict[str, int]:
    cat_ids = {}
    for name in ("operating", "capital"):
        cur.execute("INSERT INTO lease_categories(name) VALUES (?);", (name,))
        cat_ids[name] = cur.lastrowid
    return cat_ids


def _insert_year(cur: sqlite3.Cursor, label: str, order: int) -> int:
    cur.execute(
        "INSERT INTO lease_years(year_label, year_order) VALUES (?, ?);",
        (label, order),
    )
    return cur.lastrowid


def _populate_years(cur: sqlite3.Cursor) -> Dict[str, int]:
    year_ids: Dict[str, int] = {}

    # Combine all distinct year labels from real & noise data
    all_years = sorted(set(list(NOISE_YEARS.keys()) + list(OPERATING_DATA.keys())))
    for y in all_years:
        order_val = int(y) if y.isdigit() else 999  # "later years" gets 999
        year_ids[y] = _insert_year(cur, y, order_val)

    # Special synthetic labels – totals/interest/PV
    year_ids["total_minimum_lease_payments"] = _insert_year(cur, "total_minimum_lease_payments", 1000)
    year_ids["amount_representing_interest"] = _insert_year(cur, "amount_representing_interest", 1001)
    year_ids["present_value_minimum"] = _insert_year(cur, "present_value_minimum", 1002)

    return year_ids


def _insert_amount(cur: sqlite3.Cursor, year_id: int, category_id: int, amount_type: str, value):
    """Insert a single record into *lease_amounts* (FIXED placeholder count)."""
    cur.execute(
        "INSERT INTO lease_amounts(year_id, category_id, amount_type, amount_value) VALUES (?,?,?,?);",
        (year_id, category_id, amount_type, value),
    )


def _populate_amounts(cur: sqlite3.Cursor, cat_ids: Dict[str, int], year_ids: Dict[str, int]):
    # Noise years first
    for year_label, (op_val, cap_val) in NOISE_YEARS.items():
        _insert_amount(cur, year_ids[year_label], cat_ids["operating"], "minimum", op_val)
        _insert_amount(cur, year_ids[year_label], cat_ids["capital"], "minimum", cap_val)

    # Genuine disclosure data – operating
    for year_label, op_val in OPERATING_DATA.items():
        _insert_amount(cur, year_ids[year_label], cat_ids["operating"], "minimum", op_val)

    # Genuine disclosure data – capital
    for year_label, cap_val in CAPITAL_DATA.items():
        _insert_amount(cur, year_ids[year_label], cat_ids["capital"], "minimum", cap_val)

    # Aggregate totals stored redundantly for convenience
    _insert_amount(cur, year_ids["total_minimum_lease_payments"], cat_ids["operating"], "minimum", TOTAL_MINIMUM_OPERATING)
    _insert_amount(cur, year_ids["total_minimum_lease_payments"], cat_ids["capital"], "minimum", TOTAL_MINIMUM_CAPITAL)

    # Special rows – interest & present value of capital leases
    _insert_amount(cur, year_ids["amount_representing_interest"], cat_ids["capital"], "interest", CAPITAL_INTEREST)
    _insert_amount(cur, year_ids["present_value_minimum"], cat_ids["capital"], "present_value", CAPITAL_PRESENT_VALUE)

    # lease_aggregates table (pre-calculated sums)
    aggregates = [
        ("total_minimum_operating", TOTAL_MINIMUM_OPERATING),
        ("total_minimum_capital", TOTAL_MINIMUM_CAPITAL),
        ("total_minimum_both", TOTAL_MINIMUM_OPERATING + TOTAL_MINIMUM_CAPITAL),
    ]
    cur.executemany("INSERT INTO lease_aggregates(description, amount_value) VALUES (?,?);", aggregates)


def _insert_noise_expenses(cur: sqlite3.Cursor):
    expenses = [
        ("fleet_maintenance", 250.0),
        ("marketing", 120.5),
        ("office_supplies", 3.7),
    ]
    cur.executemany("INSERT INTO misc_expenses(expense_label, amount) VALUES (?,?);", expenses)


# ---------------------------------------------------------------------------
#  Public API – entry point for script execution
# ---------------------------------------------------------------------------

def create_augmented_db(path: str = "synthetic_finance.db"):
    """Create or overwrite an augmented SQLite DB at *path*."""
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Build schema & populate tables
    _create_schema(cur)
    cat_ids = _insert_categories(cur)
    year_ids = _populate_years(cur)
    _populate_amounts(cur, cat_ids, year_ids)
    _insert_noise_expenses(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
#  CLI usage
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance database (fixed version).")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be created/overwritten.",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)
