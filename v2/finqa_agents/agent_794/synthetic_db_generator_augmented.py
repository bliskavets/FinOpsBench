"""synthetic_db_generator_augmented.py

Augmented synthetic database generator for the Advance Auto Parts scenario.
--------------------------------------------------------------------------
This version purposefully introduces a *richer* schema and much more data
than the minimal database so that an agent has to navigate a multi-step path
through several tables (and ignore a lot of irrelevant noise) to arrive at
exactly the two numbers that matter for the question.

Schema overview
===============
1. companies              – master list of companies.
2. fiscal_periods         – fiscal years for each company (start / end dates).
3. allowance_balances     – *two* rows per fiscal_period_id (stage = "begin" | "end").
4. allowance_movements    – charges and deductions within the year (not needed for
                              the answer but realistic and potentially distracting).
5. inventory_reserves     – COMPLETELY IRRELEVANT to the question (decoy data).

Only a subset of the rows are actually useful (company = "Advance Auto Parts, Inc.",
fiscal_year = 2015). All other rows are intentionally added to increase search
space.
"""

import argparse
import os
import random
import sqlite3
from datetime import datetime, timedelta
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Constants with the *ground-truth* figures that will ultimately be queried
# ---------------------------------------------------------------------------
AAP_COMPANY_NAME = "Advance Auto Parts, Inc."
AAP_FISCAL_PERIODS = [
    # fiscal_year, period_start,        period_end,    begin_balance, end_balance, charges, deductions
    (2015, "2014-02-02", "2015-01-03", 13295, 16152,   17182,    -14325),
    (2016, "2015-02-01", "2016-01-02", 16152, 25758,   22067,    -12461),
    (2017, "2016-01-03", "2016-12-31", 25758, 29164,   24597,    -21191),
]

# Completely made-up additional companies to add clutter
DECOY_COMPANIES = [
    "Contoso Automotive Holdings",
    "Random Parts Unlimited",
    "SpareBits & Co.",
]

# Years we will generate random (decoy) data for every company, including AAP
DECOY_YEARS = list(range(2012, 2020))

# ---------------------------------------------------------------------------
# Helper functions to create schema and populate data
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        DROP TABLE IF EXISTS inventory_reserves;
        DROP TABLE IF EXISTS allowance_movements;
        DROP TABLE IF EXISTS allowance_balances;
        DROP TABLE IF EXISTS fiscal_periods;
        DROP TABLE IF EXISTS companies;

        CREATE TABLE companies (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            name          TEXT NOT NULL UNIQUE
        );

        CREATE TABLE fiscal_periods (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id      INTEGER NOT NULL,
            fiscal_year     INTEGER NOT NULL,
            period_start    TEXT NOT NULL,  -- ISO date
            period_end      TEXT NOT NULL,  -- ISO date
            FOREIGN KEY(company_id) REFERENCES companies(id) ON DELETE CASCADE
        );

        -- Two rows per fiscal_period_id: one for begin, one for end.
        CREATE TABLE allowance_balances (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_period_id INTEGER NOT NULL,
            stage            TEXT CHECK(stage IN ('begin','end')) NOT NULL,
            amount           INTEGER NOT NULL,
            FOREIGN KEY(fiscal_period_id) REFERENCES fiscal_periods(id) ON DELETE CASCADE
        );

        CREATE TABLE allowance_movements (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_period_id INTEGER NOT NULL,
            charges_expenses INTEGER NOT NULL,
            deductions       INTEGER NOT NULL,
            notes            TEXT,
            FOREIGN KEY(fiscal_period_id) REFERENCES fiscal_periods(id) ON DELETE CASCADE
        );

        -- Irrelevant decoy table
        CREATE TABLE inventory_reserves (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_period_id INTEGER NOT NULL,
            begin_balance    INTEGER NOT NULL,
            end_balance      INTEGER NOT NULL,
            FOREIGN KEY(fiscal_period_id) REFERENCES fiscal_periods(id) ON DELETE CASCADE
        );
        """
    )
    conn.commit()


def insert_company(conn: sqlite3.Connection, company_name: str) -> int:
    cur = conn.execute(
        "INSERT OR IGNORE INTO companies(name) VALUES (?);", (company_name,)
    )
    if cur.lastrowid is None:
        # Company already existed – fetch its id
        cur = conn.execute(
            "SELECT id FROM companies WHERE name=?;", (company_name,)
        )
        return cur.fetchone()[0]
    return cur.lastrowid


def insert_fiscal_period(
    conn: sqlite3.Connection,
    company_id: int,
    fiscal_year: int,
    start_date: str,
    end_date: str,
) -> int:
    cur = conn.execute(
        """
        INSERT INTO fiscal_periods(
            company_id, fiscal_year, period_start, period_end
        ) VALUES (?,?,?,?);
        """,
        (company_id, fiscal_year, start_date, end_date),
    )
    return cur.lastrowid


def insert_allowance_data(
    conn: sqlite3.Connection,
    fiscal_period_id: int,
    begin_balance: int,
    end_balance: int,
    charges: int,
    deductions: int,
):
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO allowance_balances(fiscal_period_id, stage, amount) VALUES (?,?,?);",
        (fiscal_period_id, "begin", begin_balance),
    )
    cur.execute(
        "INSERT INTO allowance_balances(fiscal_period_id, stage, amount) VALUES (?,?,?);",
        (fiscal_period_id, "end", end_balance),
    )
    cur.execute(
        "INSERT INTO allowance_movements(fiscal_period_id, charges_expenses, deductions, notes) VALUES (?,?,?,?);",
        (fiscal_period_id, charges, deductions, "Generated synthetic data"),
    )


def insert_decoy_inventory_reserve(conn: sqlite3.Connection, fiscal_period_id: int):
    begin = random.randint(5000, 20000)
    # Ensure some change
    end = begin + random.randint(-3000, 3000)
    conn.execute(
        "INSERT INTO inventory_reserves(fiscal_period_id, begin_balance, end_balance) VALUES (?,?,?);",
        (fiscal_period_id, begin, end),
    )

# ---------------------------------------------------------------------------
# Data population routines
# ---------------------------------------------------------------------------

def populate_advance_auto_parts(conn: sqlite3.Connection):
    """Insert *real* rows for Advance Auto Parts that correspond to the PDF."""
    company_id = insert_company(conn, AAP_COMPANY_NAME)
    for period in AAP_FISCAL_PERIODS:
        fiscal_year, start, end, begin_bal, end_bal, charges, deductions = period
        fp_id = insert_fiscal_period(conn, company_id, fiscal_year, start, end)
        insert_allowance_data(conn, fp_id, begin_bal, end_bal, charges, deductions)
        insert_decoy_inventory_reserve(conn, fp_id)


def random_date_between(start_dt: datetime, days_range: int = 360) -> str:
    return (start_dt + timedelta(days=random.randint(0, days_range))).strftime("%Y-%m-%d")


def populate_decoy_company(conn: sqlite3.Connection, company_name: str):
    """Generate lots of irrelevant data for a single company."""
    company_id = insert_company(conn, company_name)
    for year in DECOY_YEARS:
        # Skip 2015 for Advance Auto Parts, already done.
        start_date = f"{year-1}-02-01"
        # Random 364-day fiscal year end
        end_dt = datetime.strptime(start_date, "%Y-%m-%d") + timedelta(days=364)
        end_date = end_dt.strftime("%Y-%m-%d")

        fp_id = insert_fiscal_period(conn, company_id, year, start_date, end_date)

        # Random allowance numbers
        begin_bal = random.randint(8000, 30000)
        end_bal = max(0, begin_bal + random.randint(-10000, 10000))
        charges = random.randint(5000, 25000)
        deductions = -random.randint(3000, 20000)
        insert_allowance_data(conn, fp_id, begin_bal, end_bal, charges, deductions)

        # Random inventory reserve data (decoy)
        insert_decoy_inventory_reserve(conn, fp_id)

# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

def build_database(db_path: str):
    # Ensure we start from scratch each run
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_advance_auto_parts(conn)

        # Add a couple of decoy companies with plenty of useless data
        for name in DECOY_COMPANIES:
            populate_decoy_company(conn, name)

        conn.commit()
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Create the augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where the SQLite file should be written.",
    )
    args = parser.parse_args()
    build_database(args.output)


if __name__ == "__main__":
    main()
