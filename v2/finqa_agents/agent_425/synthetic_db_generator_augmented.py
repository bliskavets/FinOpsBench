import argparse
import os
import sqlite3
import random
from datetime import datetime


###############################
# Synthetic DB (Augmented)    #
###############################
# The goal of this augmented generator is to create a noticeably more
# elaborate schema than the minimal one used in step-2, while still
# retaining a reliable path to obtain the pretax pension expense values
# for 2009 and 2010.
#
# 1. We introduce a concept of FINANCIAL REPORTS (one per fiscal year).  
# 2. Each report contains many LINE-ITEMS across multiple EXPENSE
#    CATEGORIES.
# 3. Pretax pension expense is *one* of those categories.  Other (noise)
#    categories as well as additional years are inserted to increase the
#    search space and create potential distractions.
#
# Schema (PK = primary-key, FK = foreign-key):
# ----------------------------------------------------------------------
# financial_reports
#     report_id      INTEGER  PK
#     fiscal_year    INTEGER  UNIQUE
#     created_ts     TEXT     -- ISO timestamp of synthetic creation
#
# expense_categories
#     category_id    INTEGER  PK
#     name           TEXT     UNIQUE
#
# expense_line_items
#     line_id        INTEGER  PK
#     report_id      INTEGER  FK -> financial_reports.report_id
#     category_id    INTEGER  FK -> expense_categories.category_id
#     amount_million INTEGER  -- positive or negative value in millions
# ----------------------------------------------------------------------

CATEGORIES = [
    "Pretax Pension Expense",   # the *signal* category (needed to answer)
    "Health Care Costs",
    "Depreciation & Amortization",
    "Research & Development",
    "Salaries & Wages",
    "Marketing Expense",
]

SIGNAL_VALUES = {
    2009: 117,   # in millions
    2010: 41,
}

# Other random years (noise)
NOISE_YEARS = [2006, 2007, 2008, 2011, 2012]


def create_database(path: str):
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Enable FK enforcement
    cur.execute("PRAGMA foreign_keys = ON;")

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE financial_reports (
            report_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year   INTEGER NOT NULL UNIQUE,
            created_ts    TEXT    NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE expense_categories (
            category_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT    NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE expense_line_items (
            line_id        INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id      INTEGER NOT NULL,
            category_id    INTEGER NOT NULL,
            amount_million INTEGER NOT NULL,
            FOREIGN KEY (report_id)   REFERENCES financial_reports(report_id),
            FOREIGN KEY (category_id) REFERENCES expense_categories(category_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate reference tables
    # ------------------------------------------------------------------
    cur.executemany(
        "INSERT INTO expense_categories (name) VALUES (?);",
        [(name,) for name in CATEGORIES],
    )

    # Helper: map category name -> id
    cur.execute("SELECT category_id, name FROM expense_categories;")
    category_map = {name: cid for cid, name in cur.fetchall()}

    now_iso = datetime.utcnow().isoformat()

    # Insert signal years (2009 & 2010) and noise years
    all_years = list(SIGNAL_VALUES.keys()) + NOISE_YEARS
    for yr in all_years:
        cur.execute(
            "INSERT INTO financial_reports (fiscal_year, created_ts) VALUES (?, ?);",
            (yr, now_iso),
        )

    # Helper: map fiscal year -> report_id
    cur.execute("SELECT report_id, fiscal_year FROM financial_reports;")
    report_map = {fy: rid for rid, fy in cur.fetchall()}

    # ------------------------------------------------------------------
    # Populate line items
    # ------------------------------------------------------------------
    rng = random.Random(42)  # deterministic noise for reproducibility

    for year in all_years:
        report_id = report_map[year]

        # Iterate over every category and assign an amount
        for cat in CATEGORIES:
            cid = category_map[cat]
            if cat == "Pretax Pension Expense":
                # For signal years use the exact numbers; for others use noise
                amount = SIGNAL_VALUES.get(year, rng.randint(20, 200))
            else:
                # Generate some random (possibly large) expense in millions
                amount = rng.randint(30, 500)
            cur.execute(
                "INSERT INTO expense_line_items (report_id, category_id, amount_million) VALUES (?,?,?);",
                (report_id, cid, amount),
            )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database (SQLite) with multi-table schema."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    create_database(args.output)
