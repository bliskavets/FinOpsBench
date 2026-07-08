import argparse
import os
import random
import sqlite3
from datetime import date

"""
Augmented synthetic database generator.

This version expands the schema used in the basic task in order to make the
hand-crafted reasoning path longer and to add plenty of irrelevant /
distracting information.  Instead of keeping everything inside a single table
we normalise the data into four related tables:

    company              – master list of companies
    fiscal_year          – per-company fiscal-year metadata
    cash_flow_category   – distinct cash-flow line-item names
    cash_flow_fact       – numeric fact table

The answer we ultimately care about refers to the company "Skyworks
Solutions" (ticker: SKWS) and the category "net cash used in investing
activities" for fiscal years 2010 and 2009.  Those two facts are of course
inserted *exactly* as required.  Everything else is noise.
"""

###############################################################################
# Helper functions
###############################################################################

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS company (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker      TEXT UNIQUE NOT NULL,
            name        TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS fiscal_year (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id      INTEGER NOT NULL REFERENCES company(id) ON DELETE CASCADE,
            fiscal_year     INTEGER NOT NULL,                     -- e.g. 2010
            fiscal_year_end TEXT     NOT NULL                     -- ISO date string
        );

        CREATE TABLE IF NOT EXISTS cash_flow_category (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            canonical_name  TEXT UNIQUE NOT NULL,                 -- lower-case string for matching
            statement_group TEXT                                   -- e.g. Operating / Investing / Financing
        );

        CREATE TABLE IF NOT EXISTS cash_flow_fact (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year_id  INTEGER NOT NULL REFERENCES fiscal_year(id) ON DELETE CASCADE,
            category_id     INTEGER NOT NULL REFERENCES cash_flow_category(id) ON DELETE CASCADE,
            amount_thousands INTEGER NOT NULL                      -- signed integer, USD thousands
        );
        """
    )

    conn.commit()


def _insert_company(cur: sqlite3.Cursor, ticker: str, name: str) -> int:
    cur.execute(
        "INSERT INTO company (ticker, name) VALUES (?, ?);",
        (ticker, name),
    )
    return cur.lastrowid


def _insert_fiscal_year(cur: sqlite3.Cursor, company_id: int, yr: int) -> int:
    # We pick a fake fiscal year-end date: e.g. 2010-10-01 ← Oct 1 2010
    fy_end = date(yr, 10, 1).isoformat()
    cur.execute(
        "INSERT INTO fiscal_year (company_id, fiscal_year, fiscal_year_end) VALUES (?, ?, ?);",
        (company_id, yr, fy_end),
    )
    return cur.lastrowid


def _insert_category(cur: sqlite3.Cursor, name: str, section: str) -> int:
    name_lower = name.lower()
    # Try fetch existing
    cur.execute(
        "SELECT id FROM cash_flow_category WHERE canonical_name = ?;", (name_lower,)
    )
    row = cur.fetchone()
    if row:
        return row[0]
    # else insert new
    cur.execute(
        "INSERT INTO cash_flow_category (canonical_name, statement_group) VALUES (?, ?);",
        (name_lower, section),
    )
    return cur.lastrowid


def _insert_fact(cur: sqlite3.Cursor, fy_id: int, cat_id: int, amount: int):
    cur.execute(
        "INSERT INTO cash_flow_fact (fiscal_year_id, category_id, amount_thousands) VALUES (?, ?, ?);",
        (fy_id, cat_id, amount),
    )


###############################################################################
# Data population logic
###############################################################################

def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # 1. Core company we care about (Skyworks)
    skyworks_id = _insert_company(cur, "SKWS", "Skyworks Solutions")

    # 2. Add a handful of random other companies for distraction
    other_companies = [
        ("AAPL", "Apple Inc."),
        ("MSFT", "Microsoft Corporation"),
        ("TSLA", "Tesla, Inc."),
        ("AMZN", "Amazon.com, Inc."),
    ]
    other_company_ids = [
        _insert_company(cur, ticker, name) for ticker, name in other_companies
    ]

    # 3. Define a library of cash-flow categories we will sprinkle across companies
    categories_info = [
        ("net cash provided by operating activities", "Operating"),
        ("net cash used in investing activities", "Investing"),
        ("net cash used in financing activities", "Financing"),
        ("payment of dividends", "Financing"),
        ("issuance of common stock", "Financing"),
        ("purchase of property, plant and equipment", "Investing"),
    ]
    category_ids = {name: _insert_category(cur, name, grp) for name, grp in categories_info}

    # 4. Insert fiscal years and facts for Skyworks (2008–2012) with *real* data for the 2009 & 2010 rows we need
    skyworks_fy_ids = {}
    for yr in range(2008, 2013):
        fy_id = _insert_fiscal_year(cur, skyworks_id, yr)
        skyworks_fy_ids[yr] = fy_id

    # Insert all categories for each year with mostly random amounts
    rng = random.Random(42)
    for yr, fy_id in skyworks_fy_ids.items():
        for cat_name in category_ids:
            # Specific values we care about:
            if cat_name == "net cash used in investing activities" and yr == 2010:
                amount = -95329
            elif cat_name == "net cash used in investing activities" and yr == 2009:
                amount = -49528
            else:
                # Produce random but plausible numbers (negative for "used", positive for "provided")
                base = rng.randint(20_000, 250_000)
                sign = -1 if "used" in cat_name or "purchase" in cat_name else 1
                amount = sign * base
            _insert_fact(cur, fy_id, category_ids[cat_name], amount)

    # 5. Insert fiscal years & random facts for the other companies (2008–2012)
    for comp_id in other_company_ids:
        for yr in range(2008, 2013):
            fy_id = _insert_fiscal_year(cur, comp_id, yr)
            for cat_name in category_ids:
                # Pure noise amounts
                amount = rng.randint(10_000, 300_000)
                if "used" in cat_name or "purchase" in cat_name:
                    amount *= -1  # outflow
                _insert_fact(cur, fy_id, category_ids[cat_name], amount)

    conn.commit()


###############################################################################
# Main entry-point
###############################################################################

def main(db_path: str):
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    # Remove any existing DB to start fresh (important during unit tests)
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Output SQLite DB path")
    args = parser.parse_args()

    main(args.output)