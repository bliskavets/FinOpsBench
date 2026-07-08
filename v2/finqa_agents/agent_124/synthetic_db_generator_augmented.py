import argparse
import os
import random
import sqlite3
from pathlib import Path

"""
This script creates a *richer* synthetic SQLite database than the minimal one
used in the earlier stage.  The goal is to add structural and data complexity
while preserving the information path that leads to the correct answer.

Schema overview (all amounts are stored in *millions* of USD):

1. companies
   - company_id INTEGER PRIMARY KEY
   - company_name TEXT UNIQUE NOT NULL
   - ticker       TEXT UNIQUE
   - sector       TEXT

2. financial_statements
   - statement_id   INTEGER PRIMARY KEY
   - company_id     INTEGER NOT NULL  (FK -> companies)
   - fiscal_year    INTEGER NOT NULL
   - statement_type TEXT NOT NULL      -- e.g. 'income_statement', 'balance_sheet'
   - UNIQUE(company_id, fiscal_year, statement_type)

3. financial_line_items
   - item_id      INTEGER PRIMARY KEY
   - statement_id INTEGER NOT NULL  (FK -> financial_statements)
   - line_item    TEXT NOT NULL      -- e.g. 'net_revenue', 'operating_income'
   - amount       REAL NOT NULL      -- value in millions
   - unit         TEXT DEFAULT 'millions'

We will populate:
• The crucial "Entergy Arkansas, Inc." records for 2015 & 2016 (net_revenue).
• A variety of distractor companies with realistic-looking figures and extra
  line-items so that agents must select the correct company *and* the correct
  line item.
• Extra statement types (e.g. balance sheets) to increase noise.
"""

# ---------------------------------------------------------------------------
# Data generation helpers
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE companies (
            company_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT UNIQUE NOT NULL,
            ticker       TEXT UNIQUE,
            sector       TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE financial_statements (
            statement_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id     INTEGER NOT NULL,
            fiscal_year    INTEGER NOT NULL,
            statement_type TEXT NOT NULL,
            UNIQUE(company_id, fiscal_year, statement_type),
            FOREIGN KEY(company_id) REFERENCES companies(company_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE financial_line_items (
            item_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            statement_id INTEGER NOT NULL,
            line_item    TEXT NOT NULL,
            amount       REAL NOT NULL,
            unit         TEXT DEFAULT 'millions',
            FOREIGN KEY(statement_id) REFERENCES financial_statements(statement_id)
        );
        """
    )
    conn.commit()


def insert_company(cur: sqlite3.Cursor, name: str, ticker: str, sector: str) -> int:
    cur.execute(
        "INSERT INTO companies (company_name, ticker, sector) VALUES (?, ?, ?);",
        (name, ticker, sector),
    )
    return cur.lastrowid


def insert_statement(cur: sqlite3.Cursor, company_id: int, year: int, st_type: str) -> int:
    cur.execute(
        "INSERT INTO financial_statements (company_id, fiscal_year, statement_type) VALUES (?, ?, ?);",
        (company_id, year, st_type),
    )
    return cur.lastrowid


def insert_line_item(cur: sqlite3.Cursor, statement_id: int, item: str, amount: float):
    cur.execute(
        "INSERT INTO financial_line_items (statement_id, line_item, amount) VALUES (?, ?, ?);",
        (statement_id, item, amount),
    )


# ---------------------------------------------------------------------------
# Populating seed data
# ---------------------------------------------------------------------------

def populate_core_company(cur: sqlite3.Cursor):
    """Insert the *key* company (Entergy Arkansas, Inc.) and its income statements."""
    ea_id = insert_company(cur, "Entergy Arkansas, Inc.", "EAI", "Utilities")

    # 2015 income statement
    st_2015 = insert_statement(cur, ea_id, 2015, "income_statement")
    insert_line_item(cur, st_2015, "net_revenue", 1362.2)
    insert_line_item(cur, st_2015, "operating_income", 420.4)   # noise
    insert_line_item(cur, st_2015, "net_income", 312.0)         # noise

    # add corresponding balance sheet (irrelevant, more noise)
    bs_2015 = insert_statement(cur, ea_id, 2015, "balance_sheet")
    insert_line_item(cur, bs_2015, "total_assets", 5000.0)

    # 2016 income statement
    st_2016 = insert_statement(cur, ea_id, 2016, "income_statement")
    insert_line_item(cur, st_2016, "net_revenue", 1520.5)
    insert_line_item(cur, st_2016, "operating_income", 515.8)   # noise
    insert_line_item(cur, st_2016, "net_income", 404.9)         # noise

    bs_2016 = insert_statement(cur, ea_id, 2016, "balance_sheet")
    insert_line_item(cur, bs_2016, "total_assets", 5400.0)


# ---------------------------------------------------------------------------
# Utility data generation for distractor companies
# ---------------------------------------------------------------------------

SECTORS = ["Utilities", "Energy", "Tech", "Healthcare", "Manufacturing"]


def random_amount(base: float, variance: float = 0.15):
    """Return a random amount around *base* within ±variance fraction."""
    factor = 1 + random.uniform(-variance, variance)
    return round(base * factor, 1)


def populate_distractors(cur: sqlite3.Cursor, n_companies: int = 6):
    random.seed(42)

    for idx in range(n_companies):
        name = f"Fictional Co. {idx+1}"
        ticker = f"FC{idx+1}"
        sector = random.choice(SECTORS)
        comp_id = insert_company(cur, name, ticker, sector)

        # randomly choose statement years between 2013-2019
        years = random.sample(range(2013, 2020), k=4)
        for y in years:
            st = insert_statement(cur, comp_id, y, "income_statement")
            insert_line_item(cur, st, "net_revenue", random_amount(800.0))
            insert_line_item(cur, st, "operating_income", random_amount(150.0))
            insert_line_item(cur, st, "net_income", random_amount(100.0))

            # also add balance sheet with one line item
            bs = insert_statement(cur, comp_id, y, "balance_sheet")
            insert_line_item(cur, bs, "total_assets", random_amount(2400.0))


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def build_database(db_path: str):
    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    # Remove existing DB so that reruns start cleanly
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)

    try:
        create_schema(conn)
        cur = conn.cursor()

        # Insert the crucial company first so its ID is 1 (deterministic)
        populate_core_company(cur)

        # Add noise / distractors
        populate_distractors(cur, n_companies=10)

        conn.commit()
    finally:
        conn.close()


# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database for the QA benchmark."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite DB that will be generated.",
    )
    args = parser.parse_args()

    build_database(args.output)

    print(f"Augmented synthetic finance database created at: {args.output}")
