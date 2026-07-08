import argparse
import os
import sqlite3
from datetime import datetime

"""Augmented synthetic finance DB generator

This version purposefully decomposes the earlier single-table layout into a small
(relational) schema that requires *joins* and *currency conversion* to retrieve
useful information.  Extra rows and tables that are irrelevant to the target
query are also injected so that an uninformed agent has many more potential
paths (and traps).

Schema (all amounts are expressed *in millions* of the local currency):

    plan_categories (plan_id PK, name)
    regions         (region_id PK, name, is_us)
    fx_rates        (rate_id PK, fiscal_year, currency_code, usd_per_unit)
    expenses        (expense_id PK, fiscal_year, plan_id → plan_categories,
                     region_id → regions, amount_local, currency_code)

The value we ultimately care about (“defined benefit – Non-US – 2009/2010”) is
now split across two different foreign regions (Germany/EUR and Japan/JPY) and
must be aggregated *after* converting to USD with the help of fx_rates.
"""

# ---------------------------------------------------------------------------
# Fixed reference data that we will load into the DB.
# ---------------------------------------------------------------------------
PLAN_CATEGORIES = [
    (1, "defined contribution"),
    (2, "defined benefit"),
    (3, "other retirement"),
]

REGIONS = [
    (1, "United States", 1),  # is_us = 1 → True
    (2, "Germany", 0),
    (3, "Japan", 0),
    (4, "Canada", 0),      # purely a distractor row
]

# Exchange rates – USD **per** 1 unit of the local currency.  These figures are
# meant to be plausible, not historically precise.
FX_RATES = [
    # fiscal_year, currency_code, usd_per_unit
    (2008, "USD", 1.00),
    (2008, "EUR", 1.47),
    (2008, "JPY", 0.0093),

    (2009, "USD", 1.00),
    (2009, "EUR", 1.40),
    (2009, "JPY", 0.0110),

    (2010, "USD", 1.00),
    (2010, "EUR", 1.33),
    (2010, "JPY", 0.0120),
]

# Expense figures (amounts are *millions* of the currency stated in
# `currency_code`).  The numbers have been chosen such that, after conversion to
# USD and aggregation across the two foreign regions, they exactly reproduce
# the values used in the simple environment (10.9 and 11.7 USD millions).
EXPENSE_ROWS = [
    # fiscal_year, plan_id, region_id, amount_local, currency_code
    # ---------------------------------------------------------------------
    # === Non-US • defined benefit –>  key figures for the task  ===
    (2008, 2, 2, 5.5,   "EUR"),   # Germany
    (2008, 2, 3, 625.0, "JPY"),   # Japan

    (2009, 2, 2, 4.5,   "EUR"),
    (2009, 2, 3, 418.2, "JPY"),

    (2010, 2, 2, 6.8,   "EUR"),
    (2010, 2, 3, 221.3, "JPY"),

    # === US • defined benefit –> distractor but legitimate data  ===
    (2008, 2, 1, 47.8, "USD"),
    (2009, 2, 1, 48.3, "USD"),
    (2010, 2, 1, 49.1, "USD"),

    # === defined contribution –> more noise  ===
    (2008, 1, 1, 22.6, "USD"),  # US
    (2009, 1, 1, 21.5, "USD"),
    (2010, 1, 1, 20.5, "USD"),

    (2009, 1, 4, 3.2,  "CAD"),  # Canadian DC plan (irrelevant, even different currency not present in FX table)

    # === Other retirement categories –> total red-herrings  ===
    (2010, 3, 2, 1.2,  "EUR"),
]

# ---------------------------------------------------------------------------
# Database-generation helpers
# ---------------------------------------------------------------------------

def create_schema(cur: sqlite3.Cursor):
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE plan_categories (
            plan_id     INTEGER PRIMARY KEY,
            name        TEXT NOT NULL UNIQUE
        );

        CREATE TABLE regions (
            region_id   INTEGER PRIMARY KEY,
            name        TEXT NOT NULL UNIQUE,
            is_us       INTEGER NOT NULL CHECK (is_us IN (0,1))
        );

        CREATE TABLE fx_rates (
            rate_id         INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year     INTEGER NOT NULL,
            currency_code   TEXT NOT NULL,
            usd_per_unit    REAL  NOT NULL,
            UNIQUE(fiscal_year, currency_code)
        );

        CREATE TABLE expenses (
            expense_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year     INTEGER NOT NULL,
            plan_id         INTEGER NOT NULL,
            region_id       INTEGER NOT NULL,
            amount_local    REAL NOT NULL,
            currency_code   TEXT NOT NULL,
            FOREIGN KEY(plan_id)   REFERENCES plan_categories(plan_id),
            FOREIGN KEY(region_id) REFERENCES regions(region_id)
        );
        """
    )


def seed_static_tables(cur: sqlite3.Cursor):
    cur.executemany("INSERT INTO plan_categories (plan_id, name) VALUES (?, ?)", PLAN_CATEGORIES)
    cur.executemany("INSERT INTO regions (region_id, name, is_us) VALUES (?, ?, ?)", REGIONS)
    cur.executemany(
        "INSERT INTO fx_rates (fiscal_year, currency_code, usd_per_unit) VALUES (?, ?, ?)",
        FX_RATES,
    )
    cur.executemany(
        """
        INSERT INTO expenses (fiscal_year, plan_id, region_id, amount_local, currency_code)
        VALUES (?, ?, ?, ?, ?)
        """,
        EXPENSE_ROWS,
    )


def generate_db(db_path: str):
    # Ensure we start fresh
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)
    seed_static_tables(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    t0 = datetime.utcnow()
    generate_db(args.output)
    dt = datetime.utcnow() - t0
    print(f"Augmented synthetic DB generated at {args.output} (took {dt.total_seconds():.2f}s)")


if __name__ == "__main__":
    main()
