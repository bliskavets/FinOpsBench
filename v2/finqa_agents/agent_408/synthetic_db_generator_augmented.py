import argparse
import sqlite3
import random
from typing import List, Tuple

"""
This augmented DB generator expands the simple single–table schema used in the
previous steps into a small relational model that more realistically separates
companies, fiscal years and balance-sheet items.  In addition, it injects extra
rows for two decoy companies and for balance-sheet items that are not needed to
answer the target query.  An agent that naively scans the DB will therefore
have to reason about which company and which item are truly relevant.

Schema overview
---------------
companies(id INTEGER PK, name TEXT UNIQUE)
fiscal_years(id INTEGER PK, company_id INTEGER FK->companies(id), year INTEGER)
balance_sheet_items(id INTEGER PK, item_name TEXT UNIQUE)
balance_values(id INTEGER PK,
               fiscal_year_id INTEGER FK->fiscal_years(id),
               item_id INTEGER FK->balance_sheet_items(id),
               value REAL)
"""

# ---------------------------------------------------------------------------
# Deterministic helper so we always generate the same random numbers for the
# decoy data.  This keeps the expected answer stable across invocations.
# ---------------------------------------------------------------------------
random.seed(42)

TARGET_COMPANY = "TargetCorp"  # Only this company matters for the final answer
DECOY_COMPANIES = ["OtherCorp", "AnotherInc"]
YEARS = [2012, 2013, 2014, 2015]  # Include a couple of extra irrelevant years

BALANCE_SHEET_ITEM_NAMES = [
    "cash_cash_equivalents_and_marketable_securities",
    "short_term_borrowings",
    "current_portion_of_long_term_debt",
    "long_term_debt",
    "total_debt",
]

# Ground-truth values for the target company that will allow the agent to
# compute the percentage change requested in the task.
TARGET_NUMBERS: List[Tuple[str, int, float]] = [
    ("total_debt", 2013, 1662.5),
    ("total_debt", 2014, 1732.8),
    # The following are filler values that are *not* needed for the answer but
    # make the DB look realistic.
    ("cash_cash_equivalents_and_marketable_securities", 2013, 1642.1),
    ("cash_cash_equivalents_and_marketable_securities", 2014, 1667.2),
    ("long_term_debt", 2013, 1129.8),
    ("long_term_debt", 2014, 1623.5),
]


def create_schema(cur: sqlite3.Cursor):
    cur.executescript(
        """
        DROP TABLE IF EXISTS balance_values;
        DROP TABLE IF EXISTS fiscal_years;
        DROP TABLE IF EXISTS balance_sheet_items;
        DROP TABLE IF EXISTS companies;

        CREATE TABLE companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE fiscal_years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            UNIQUE(company_id, year),
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );

        CREATE TABLE balance_sheet_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE balance_values (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year_id INTEGER NOT NULL,
            item_id INTEGER NOT NULL,
            value REAL NOT NULL,
            UNIQUE(fiscal_year_id, item_id),
            FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_years(id),
            FOREIGN KEY (item_id) REFERENCES balance_sheet_items(id)
        );
        """
    )


def insert_reference_lists(cur: sqlite3.Cursor):
    # Insert companies
    for company in [TARGET_COMPANY] + DECOY_COMPANIES:
        cur.execute("INSERT INTO companies(name) VALUES (?)", (company,))

    # Insert balance-sheet items
    for item in BALANCE_SHEET_ITEM_NAMES:
        cur.execute("INSERT INTO balance_sheet_items(item_name) VALUES (?)", (item,))

    # Insert fiscal years for every company and every year in YEARS
    cur.execute("SELECT id, name FROM companies")
    company_rows = cur.fetchall()
    for company_id, _ in company_rows:
        for yr in YEARS:
            cur.execute(
                "INSERT INTO fiscal_years(company_id, year) VALUES (?, ?)",
                (company_id, yr),
            )


def insert_balance_values(cur: sqlite3.Cursor):
    """Populate the balance_values table with both target and decoy rows."""

    # Build helper maps for quick FK lookups
    cur.execute("SELECT id, item_name FROM balance_sheet_items")
    item_map = {name: _id for _id, name in cur.fetchall()}

    cur.execute("SELECT fy.id, c.name, fy.year FROM fiscal_years fy JOIN companies c ON c.id = fy.company_id")
    fy_map = {(name, yr): fy_id for fy_id, name, yr in cur.fetchall()}

    # 1) Insert the ground-truth rows for the target company
    for item, yr, val in TARGET_NUMBERS:
        fy_id = fy_map[(TARGET_COMPANY, yr)]
        item_id = item_map[item]
        cur.execute(
            "INSERT INTO balance_values(fiscal_year_id, item_id, value) VALUES (?, ?, ?)",
            (fy_id, item_id, val),
        )

    # 2) Insert random decoy numbers for every item, every year and every decoy company
    for company in DECOY_COMPANIES:
        for yr in YEARS:
            for item in BALANCE_SHEET_ITEM_NAMES:
                # Skip combination if we randomly decide so to add some sparsity
                if random.random() < 0.15:
                    continue
                value = round(random.uniform(50.0, 2500.0), 1)
                fy_id = fy_map[(company, yr)]
                item_id = item_map[item]
                cur.execute(
                    "INSERT OR IGNORE INTO balance_values(fiscal_year_id, item_id, value) VALUES (?, ?, ?)",
                    (fy_id, item_id, value),
                )

    # 3) Insert a smattering of additional, irrelevant years for the target company
    for yr in [2012, 2015]:
        for item in BALANCE_SHEET_ITEM_NAMES:
            if (item, yr) in [(t[0], t[1]) for t in TARGET_NUMBERS]:
                continue
            value = round(random.uniform(50.0, 2500.0), 1)
            fy_id = fy_map[(TARGET_COMPANY, yr)]
            item_id = item_map[item]
            cur.execute(
                "INSERT OR IGNORE INTO balance_values(fiscal_year_id, item_id, value) VALUES (?, ?, ?)",
                (fy_id, item_id, value),
            )


def create_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)
    insert_reference_lists(cur)
    insert_balance_values(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance database with multiple tables and decoy data.",
    )
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path to the SQLite DB file that will be created.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()