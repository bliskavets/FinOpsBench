import argparse
import random
import sqlite3
from pathlib import Path

"""Synthetic (augmented) finance database builder
-------------------------------------------------
This script generates a *richer* SQLite database than the one used in the
minimal set-up.  The goal is to make the environment noisier and the data
model a little deeper so that an agent has to perform several hops in order
to obtain the two numbers required to answer the question

    "What is the basic net income (loss) attributable to common shareholders
     as a percentage of diluted net income (loss) attributable to common
     shareholders in 2008 for Duke Realty Corporation?"

Schema overview
===============
companies
    id          INTEGER PK
    name        TEXT UNIQUE NOT NULL

statements
    id          INTEGER PK
    company_id  INTEGER  – FK -> companies.id
    statement_type TEXT  – e.g. 'income_statement', 'balance_sheet'

line_items
    id             INTEGER PK
    statement_id   INTEGER – FK -> statements.id
    item_name      TEXT     – full textual description of the line item

financial_data
    id            INTEGER PK
    line_item_id  INTEGER  – FK -> line_items.id
    fiscal_year   INTEGER
    value         REAL     – stored as a pure number (positive or negative)

Only a tiny subset of the rows are actually relevant to the final answer, but
lots of decoy data is added so that agents must reason about *which* rows are
important.
"""

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
DB_DEFAULT_PATH = "synthetic_finance.db"
TARGET_COMPANY_NAME = "duke realty corporation"

# Correct values pulled from the scenario table
DUKE_2008_BASIC = 48777.0
DUKE_2008_DILUTED = 51417.0


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def build_schema(cur: sqlite3.Cursor) -> None:
    """Creates all tables (no data)."""
    cur.executescript(
        """
        CREATE TABLE companies (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE statements (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id    INTEGER NOT NULL,
            statement_type TEXT NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );

        CREATE TABLE line_items (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            statement_id INTEGER NOT NULL,
            item_name    TEXT NOT NULL,
            FOREIGN KEY(statement_id) REFERENCES statements(id)
        );

        CREATE TABLE financial_data (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            line_item_id INTEGER NOT NULL,
            fiscal_year  INTEGER NOT NULL,
            value        REAL NOT NULL,
            FOREIGN KEY(line_item_id) REFERENCES line_items(id)
        );
        """
    )


# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

random.seed(42)  # ensure reproducibility

def add_company(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("INSERT INTO companies (name) VALUES (?);", (name.lower(),))
    return cur.lastrowid


def add_statement(cur: sqlite3.Cursor, company_id: int, statement_type: str) -> int:
    cur.execute(
        "INSERT INTO statements (company_id, statement_type) VALUES (?, ?);",
        (company_id, statement_type),
    )
    return cur.lastrowid


def add_line_item(cur: sqlite3.Cursor, statement_id: int, item_name: str) -> int:
    cur.execute(
        "INSERT INTO line_items (statement_id, item_name) VALUES (?, ?);",
        (statement_id, item_name.lower()),
    )
    return cur.lastrowid


def add_financial_value(cur: sqlite3.Cursor, line_item_id: int, year: int, value: float):
    cur.execute(
        "INSERT INTO financial_data (line_item_id, fiscal_year, value) VALUES (?, ?, ?);",
        (line_item_id, year, value),
    )


# ---------------------------------------------------------------------------
# Main DB build routine
# ---------------------------------------------------------------------------

def build_db(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # start clean
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1) schema
    build_schema(cur)

    # 2) companies -----------------------------------------------------------
    duke_id = add_company(cur, TARGET_COMPANY_NAME)
    acme_id = add_company(cur, "acme corporation")
    glob_id = add_company(cur, "global industries")

    # 3) statements ----------------------------------------------------------
    duke_income_stmt = add_statement(cur, duke_id, "income_statement")
    acme_income_stmt = add_statement(cur, acme_id, "income_statement")
    glob_income_stmt = add_statement(cur, glob_id, "income_statement")

    # 4) line items ----------------------------------------------------------
    # Relevant line items for Duke
    duke_basic_li = add_line_item(cur, duke_income_stmt, "basic net income (loss) attributable to common shareholders")
    duke_diluted_li = add_line_item(cur, duke_income_stmt, "diluted net income (loss) attributable to common shareholders")

    # Decoy line items for Duke & others
    generic_items = [
        "revenue",
        "operating expenses",
        "gross profit",
        "interest expense",
        "earnings before tax",
    ]

    # Add decoy items for all statements
    def add_decoys(statement_id):
        for name in generic_items:
            add_line_item(cur, statement_id, name)

    add_decoys(duke_income_stmt)
    add_decoys(acme_income_stmt)
    add_decoys(glob_income_stmt)

    # 5) financial values ----------------------------------------------------
    years = [2006, 2007, 2008, 2009, 2010, 2011]

    # Populate DUKE relevant values (basic & diluted)
    for yr in years:
        if yr == 2008:
            add_financial_value(cur, duke_basic_li, yr, DUKE_2008_BASIC)
            add_financial_value(cur, duke_diluted_li, yr, DUKE_2008_DILUTED)
        else:
            # Put random-ish numbers
            add_financial_value(cur, duke_basic_li, yr, random.uniform(30000, 70000))
            add_financial_value(cur, duke_diluted_li, yr, random.uniform(30000, 70000))

    # Populate decoy line items with random values for all companies/years
    all_line_items = cur.execute("SELECT id FROM line_items").fetchall()
    for (li_id,) in all_line_items:
        # Skip the two important DUKE line items—they are already fully populated
        if li_id in (duke_basic_li, duke_diluted_li):
            continue
        for yr in years:
            add_financial_value(cur, li_id, yr, random.uniform(1e5, 5e5))

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entrypoint
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument("--output", default=DB_DEFAULT_PATH, help="Output SQLite DB path")
    args = parser.parse_args()

    build_db(Path(args.output))


if __name__ == "__main__":
    main()
