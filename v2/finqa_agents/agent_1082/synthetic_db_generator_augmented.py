import argparse
import os
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
This augmented version of the DB generator makes the environment *much* more
realistic than the minimal DB produced in step-2.  The new schema introduces
several tables, multiple companies, several fiscal years, and a variety of
financial statement items (many of which are irrelevant to the target query).
The necessary information (Entergy Texas’s net revenue for 2009 & 2010) is
still present, but it is now hidden in a richer data set so that an agent must
navigate a slightly longer path to obtain it.

Schema
======
companies
    company_id  INTEGER  PRIMARY KEY AUTOINCREMENT
    name        TEXT     UNIQUE NOT NULL

financial_statements
    statement_id INTEGER PRIMARY KEY AUTOINCREMENT
    company_id   INTEGER REFERENCES companies(company_id)
    fiscal_year  INTEGER NOT NULL
    statement_type TEXT  -- e.g. "income_statement", "balance_sheet"

income_statement_items
    item_id      INTEGER PRIMARY KEY AUTOINCREMENT
    statement_id INTEGER REFERENCES financial_statements(statement_id)
    item         TEXT                 -- e.g. "net_revenue", "operating_income"
    amount       REAL                 -- value in *millions* of USD
    unit         TEXT DEFAULT 'million_usd'

The information required to answer the question corresponds to the rows where
    company.name          == "Entergy Texas"
    financial_statements.fiscal_year IN (2009, 2010)
    income_statement_items.item      == "net_revenue"

Several other companies, fiscal years and financial items are inserted to
increase the noise-to-signal ratio.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_connection(path: str) -> sqlite3.Connection:
    Path(os.path.dirname(os.path.abspath(path))).mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(path)


def init_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            company_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_statements (
            statement_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id    INTEGER NOT NULL,
            fiscal_year   INTEGER NOT NULL,
            statement_type TEXT NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(company_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS income_statement_items (
            item_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            statement_id INTEGER NOT NULL,
            item         TEXT NOT NULL,
            amount       REAL NOT NULL,
            unit         TEXT DEFAULT 'million_usd',
            FOREIGN KEY(statement_id) REFERENCES financial_statements(statement_id)
        );
        """
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Seeding helpers
# ---------------------------------------------------------------------------

def insert_company(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("INSERT OR IGNORE INTO companies(name) VALUES (?)", (name,))
    cur.execute("SELECT company_id FROM companies WHERE name = ?", (name,))
    return cur.fetchone()[0]


def insert_fin_statement(cur: sqlite3.Cursor, company_id: int, year: int, stmt_type: str) -> int:
    cur.execute(
        """
        INSERT INTO financial_statements(company_id, fiscal_year, statement_type)
        VALUES (?, ?, ?)
        """,
        (company_id, year, stmt_type),
    )
    return cur.lastrowid


def insert_income_item(cur: sqlite3.Cursor, statement_id: int, item: str, amount: float):
    cur.execute(
        """
        INSERT INTO income_statement_items(statement_id, item, amount)
        VALUES (?, ?, ?)
        """,
        (statement_id, item, amount),
    )


# ---------------------------------------------------------------------------
# Data Seeding Logic
# ---------------------------------------------------------------------------

def seed_data(conn: sqlite3.Connection):
    random.seed(42)  # determinism
    cur = conn.cursor()

    # 1) Insert companies
    entergy_texas_id = insert_company(cur, "Entergy Texas")
    faux_energy_id   = insert_company(cur, "Faux Energy")
    omni_power_id    = insert_company(cur, "Omni Power Corp")

    # 2) Prepare a helper to create random-ish financials for distraction
    def generate_random_income(statement_id: int):
        possible_items = [
            "net_revenue",
            "gross_revenue",
            "operating_income",
            "ebitda",
            "net_income",
        ]
        for itm in possible_items:
            # random amounts between 100 and 1000
            amt = round(random.uniform(100, 1000), 1)
            insert_income_item(cur, statement_id, itm, amt)

    # 3) Insert Entergy Texas TRUE data for 2009 & 2010
    for yr, true_amount in [(2009, 485.1), (2010, 540.2)]:
        stmt_id = insert_fin_statement(cur, entergy_texas_id, yr, "income_statement")
        # Insert the true net revenue first
        insert_income_item(cur, stmt_id, "net_revenue", true_amount)
        # Fill the statement with other distracting figures
        for other in ["gross_revenue", "operating_income", "net_income", "ebitda"]:
            generate_val = round(random.uniform(300, 1500), 1)
            insert_income_item(cur, stmt_id, other, generate_val)

    # 4) Add additional years for Entergy Texas with *fake* values
    for yr in [2008, 2011, 2012]:
        stmt_id = insert_fin_statement(cur, entergy_texas_id, yr, "income_statement")
        generate_random_income(stmt_id)

    # 5) Add multiple years for the two other companies
    for company_id in [faux_energy_id, omni_power_id]:
        for yr in range(2008, 2013):
            stmt_id = insert_fin_statement(cur, company_id, yr, "income_statement")
            generate_random_income(stmt_id)

    conn.commit()


# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Output path for the SQLite DB file (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # If an old DB exists, wipe it out to ensure fresh state
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = create_connection(args.output)
    init_schema(conn)
    seed_data(conn)
    conn.close()


if __name__ == "__main__":
    main()