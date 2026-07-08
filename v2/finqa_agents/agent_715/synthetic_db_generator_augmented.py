import argparse
import os
import random
import sqlite3
from typing import List, Tuple

"""
This script generates an *augmented* version of the synthetic finance
SQLite database.  In comparison with the simple version produced by
`synthetic_db_generator.py`, this edition

1.  Splits aggregated values into granular *components* for both
    expenses and liabilities.
2.  Stores monetary amounts in *thousands* of USD instead of millions
    to force an additional conversion hop.
3.  Adds a handful of extra, irrelevant tables/rows to increase noise.

The correct answer to the evaluation question (ratio between accrued
liabilities and expenses for 2006) is still derivable – but now
requires:
    • summing the components recorded for the target year; then
    • converting thousands → millions; then
    • computing the ratio.
"""

###############################################################################
# Helpers
###############################################################################

def exec_many(cur: sqlite3.Cursor, stmt: str, rows: List[Tuple]):
    cur.executemany(stmt, rows)

###############################################################################
# Core – schema + data
###############################################################################

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # ────────────────────────────────────────────────────────────────────────
    #  Expense side
    # ────────────────────────────────────────────────────────────────────────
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
        CREATE TABLE IF NOT EXISTS personal_injury_expense_line_items (
            year                INTEGER NOT NULL,
            category_id         INTEGER NOT NULL,
            amount_thousands    REAL    NOT NULL,
            FOREIGN KEY (category_id) REFERENCES expense_categories(id)
        );
        """
    )

    # ────────────────────────────────────────────────────────────────────────
    #  Liability side
    # ────────────────────────────────────────────────────────────────────────
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS liability_categories (
            id      INTEGER PRIMARY KEY,
            name    TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS personal_injury_liability_components (
            year                INTEGER NOT NULL,
            category_id         INTEGER NOT NULL,
            amount_thousands    REAL    NOT NULL,
            FOREIGN KEY (category_id) REFERENCES liability_categories(id)
        );
        """
    )

    # ────────────────────────────────────────────────────────────────────────
    #  Irrelevant noise tables (to mislead naïve agents)
    # ────────────────────────────────────────────────────────────────────────
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS depreciation_expenses (
            year            INTEGER PRIMARY KEY,
            amount_musd     REAL    NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS environmental_reserve_balance (
            year            INTEGER PRIMARY KEY,
            reserve_musd    REAL    NOT NULL
        );
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # ────────────────────────────────────────────────────────────────────
    # Categories
    # ────────────────────────────────────────────────────────────────────
    expense_cats = ["Medical", "Legal", "Rehabilitation"]
    liability_cats = ["Asserted claims", "Unasserted claims"]

    exec_many(
        cur,
        "INSERT OR IGNORE INTO expense_categories (name) VALUES (?);",
        [(c,) for c in expense_cats],
    )
    exec_many(
        cur,
        "INSERT OR IGNORE INTO liability_categories (name) VALUES (?);",
        [(c,) for c in liability_cats],
    )

    # Fetch category IDs for FK wiring
    cur.execute("SELECT id, name FROM expense_categories;")
    exp_cat_ids = {name: cid for cid, name in cur.fetchall()}
    cur.execute("SELECT id, name FROM liability_categories;")
    liab_cat_ids = {name: cid for cid, name in cur.fetchall()}

    # ────────────────────────────────────────────────────────────────────
    #  Expense data  (amount in *thousands*)
    # ────────────────────────────────────────────────────────────────────
    # 2006 total = 240 million  ⇒  240 000 thousands – we distribute
    # randomly across the three categories but keep the exact total.
    def split_total(total_thousands: float, n_parts: int) -> List[float]:
        """Utility: random-ish split that still sums to *total* exactly."""
        # generate n_parts-1 random cut points inside (0,total), sort them
        cuts = sorted(random.uniform(0, total_thousands) for _ in range(n_parts - 1))
        parts = []
        prev = 0.0
        for c in cuts + [total_thousands]:
            parts.append(round(c - prev, 2))  # 2-cent precision
            prev = c
        return parts

    expense_rows = []
    for yr, total_musd in [(2004, 288.0), (2005, 247.0), (2006, 240.0)]:
        parts = split_total(total_musd * 1000, 3)  # thousands
        for cat_name, amount in zip(expense_cats, parts):
            expense_rows.append((yr, exp_cat_ids[cat_name], amount))

    exec_many(
        cur,
        """
        INSERT INTO personal_injury_expense_line_items
              (year, category_id, amount_thousands)
        VALUES (?, ?, ?);
        """,
        expense_rows,
    )

    # ────────────────────────────────────────────────────────────────────
    #  Liability data  (amount in *thousands*)
    # ────────────────────────────────────────────────────────────────────
    liability_rows = []
    for yr, total_musd in [(2005, 619.0), (2006, 631.0)]:
        # split 87 % asserted / 13 % unasserted (rounded)
        asserted = round(total_musd * 0.87 * 1000, 2)
        unasserted = round(total_musd * 0.13 * 1000, 2)
        liability_rows.extend(
            [
                (yr, liab_cat_ids["Asserted claims"], asserted),
                (yr, liab_cat_ids["Unasserted claims"], unasserted),
            ]
        )

    exec_many(
        cur,
        """
        INSERT INTO personal_injury_liability_components
              (year, category_id, amount_thousands)
        VALUES (?, ?, ?);
        """,
        liability_rows,
    )

    # ────────────────────────────────────────────────────────────────────
    #  Irrelevant / distracting tables
    # ────────────────────────────────────────────────────────────────────
    exec_many(
        cur,
        "INSERT OR REPLACE INTO depreciation_expenses (year, amount_musd) VALUES (?, ?);",
        [
            (2004, 1.0),
            (2005, 1.1),
            (2006, 1.2),
        ],
    )

    exec_many(
        cur,
        "INSERT OR REPLACE INTO environmental_reserve_balance (year, reserve_musd) VALUES (?, ?);",
        [
            (2004, 550.0),
            (2005, 575.0),
            (2006, 590.0),
        ],
    )

    conn.commit()

###############################################################################
# Entry-point CLI
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Generate *augmented* synthetic finance database for the personal-injury scenario.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database file.",
    )
    args = parser.parse_args()

    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
        print(f"Augmented synthetic database generated at {args.output}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
