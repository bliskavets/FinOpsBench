import argparse
import sqlite3
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Synthetic database generator (AUGMENTED VERSION)
# ---------------------------------------------------------------------------
# This script produces a *richer* schema than the minimal one created in
# synthetic_db_generator.py.  The goal is to increase the reasoning depth an
# agent must traverse to reach the figures relevant to the target question:
#     "What is the percent increase in rent expense from 2012 to 2013?"
#
# Key design choices that add complexity yet preserve answer‐reachability:
#   1️⃣  Expense data are now split across two tables – expense_categories
#       and expense_records – instead of a single flat table.  Retrieving a
#       specific expense therefore requires an extra lookup hop.
#   2️⃣  Multiple *non-rent* categories and years are inserted to create
#       distractors that a less disciplined agent might pursue.
#   3️⃣  Additional, wholly irrelevant tables (lease_commitments,
#       performance_share_valuations) are included to deepen the catalogue of
#       potential red-herrings without interfering with the ground-truth
#       path.
# ---------------------------------------------------------------------------


###############################################################################
# Helper functions
###############################################################################

def create_schema(cur: sqlite3.Cursor):
    """Create all tables required for the augmented environment."""

    # --- Expense subsystem --------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS expense_categories (
            id      INTEGER PRIMARY KEY,
            name    TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS expense_records (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            year          INTEGER NOT NULL,
            category_id   INTEGER NOT NULL,
            amount_million REAL    NOT NULL,
            FOREIGN KEY (category_id) REFERENCES expense_categories(id)
        );
        """
    )

    # --- Lease commitments (distractor) -------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS lease_commitments (
            year INTEGER PRIMARY KEY,
            operating_leases_million  REAL,
            marketing_sponsorship_million REAL,
            total_million REAL
        );
        """
    )

    # --- Performance share valuations (distractor) --------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS performance_share_valuations (
            grant_year INTEGER PRIMARY KEY,
            fair_value_usd REAL
        );
        """
    )


###############################################################################
# Data population
###############################################################################

def populate_expense_tables(cur: sqlite3.Cursor):
    """Insert rows for several expense categories across multiple years."""

    # 1️⃣  Categories ---------------------------------------------------------
    categories: List[Tuple[int, str]] = [
        (1, "Rent Expense"),
        (2, "Advertising Expense"),
        (3, "Salaries Expense"),
        (4, "Research & Development Expense"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO expense_categories(id, name) VALUES(?, ?);",
        categories,
    )

    # 2️⃣  Expense figures ----------------------------------------------------
    # Note: amounts are in *millions* of USD.
    expense_rows: List[Tuple[int, int, float]] = []  # (year, category_id, amount)

    # --- Rent expense (truthful figures) ------------------------------------
    rent_figures = {
        2011: 76.0,
        2012: 89.0,
        2013: 94.0,
        2014: 96.5,  # additional year to distract
    }
    for yr, amt in rent_figures.items():
        expense_rows.append((yr, 1, amt))

    # --- Advertising expense (dummy data) -----------------------------------
    adv_figures = {2011: 120.0, 2012: 128.0, 2013: 135.0, 2014: 138.0}
    for yr, amt in adv_figures.items():
        expense_rows.append((yr, 2, amt))

    # --- Salaries expense (dummy data) --------------------------------------
    salary_figures = {2011: 450.0, 2012: 470.0, 2013: 495.0, 2014: 520.0}
    for yr, amt in salary_figures.items():
        expense_rows.append((yr, 3, amt))

    # --- R&D expense (dummy data) -------------------------------------------
    rnd_figures = {2011: 60.0, 2012: 64.0, 2013: 70.0, 2014: 78.0}
    for yr, amt in rnd_figures.items():
        expense_rows.append((yr, 4, amt))

    cur.executemany(
        """
        INSERT INTO expense_records(year, category_id, amount_million)
        VALUES(?, ?, ?);
        """,
        expense_rows,
    )


def populate_lease_commitments(cur: sqlite3.Cursor):
    """Insert lease commitment figures purely for distraction purposes."""
    rows = [
        (2014, 216.0, 116.0, 332.0),
        (2015, 194.0, 117.0, 311.0),
        (2016, 104.0, 61.0, 165.0),
        (2017, 89.0, 54.0, 143.0),
        (2018, 74.0, 54.0, 128.0),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO lease_commitments(year, operating_leases_million, marketing_sponsorship_million, total_million) VALUES(?, ?, ?, ?);",
        rows,
    )


def populate_performance_share_valuations(cur: sqlite3.Cursor):
    """Insert historical Monte Carlo–based fair values (irrelevant)."""
    rows = [
        (2011, 85.05),
        (2012, 97.84),
        (2013, 164.14),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO performance_share_valuations(grant_year, fair_value_usd) VALUES(?, ?);",
        rows,
    )


def build_database(db_path: str):
    """Create the augmented SQLite database and populate it with data."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1️⃣  Schema creation
    create_schema(cur)

    # 2️⃣  Populate with data
    populate_expense_tables(cur)
    populate_lease_commitments(cur)
    populate_performance_share_valuations(cur)

    conn.commit()
    conn.close()


###############################################################################
# Entry-point CLI
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic SQLite DB for the Visa rent-expense scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path of SQLite DB to create")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
