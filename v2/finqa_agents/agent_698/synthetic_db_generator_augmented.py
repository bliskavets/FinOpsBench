import argparse
import os
import random
import sqlite3
from pathlib import Path

"""
Augmented Synthetic DB Generator (step 5)
========================================
This script creates a *richer* SQLite database that still contains the facts
needed to answer the rent-expense question, but is deliberately more noisy and
structured in a way that forces an agent to perform a couple of hops through
helper tools (added in the next step).

Schema
------
1. companies
   • company_id  TEXT PRIMARY KEY   (ticker-like id, e.g. "UA")
   • company_name TEXT              (full legal name)

2. accounts
   • account_id  TEXT PRIMARY KEY   (short code, e.g. "RENT")
   • account_name TEXT              (human readable)

3. sgna_expenses_quarterly
   • company_id     TEXT  (FK → companies)
   • account_id     TEXT  (FK → accounts)
   • fiscal_year    INTEGER
   • fiscal_quarter INTEGER  -- 1..4
   • amount_million REAL     -- value for the quarter in millions USD
   PRIMARY KEY (company_id, account_id, fiscal_year, fiscal_quarter)

Only the combination (company_id="UA", account_id="RENT") and the years 2015 &
2016 are **relevant** to the final answer, but we inject plenty of other rows to
increase distraction.
"""

###############################################################################
# Helper functions
###############################################################################

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS companies (
            company_id   TEXT PRIMARY KEY,
            company_name TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS accounts (
            account_id   TEXT PRIMARY KEY,
            account_name TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS sgna_expenses_quarterly (
            company_id     TEXT,
            account_id     TEXT,
            fiscal_year    INTEGER,
            fiscal_quarter INTEGER,
            amount_million REAL,
            PRIMARY KEY (company_id, account_id, fiscal_year, fiscal_quarter),
            FOREIGN KEY (company_id) REFERENCES companies(company_id),
            FOREIGN KEY (account_id) REFERENCES accounts(account_id)
        );
        """
    )
    conn.commit()


def insert_reference_data(conn: sqlite3.Connection):
    companies = [
        ("UA", "Under Armour, Inc."),
        ("NKE", "Nike, Inc."),
        ("ADD", "Adidas AG"),
    ]
    accounts = [
        ("RENT", "Rent Expense (SG&A)"),
        ("SAL", "Salaries & Wages"),
        ("MKT", "Marketing & Advertising"),
    ]
    conn.executemany("INSERT OR IGNORE INTO companies(company_id, company_name) VALUES (?, ?);", companies)
    conn.executemany("INSERT OR IGNORE INTO accounts(account_id, account_name) VALUES (?, ?);", accounts)
    conn.commit()


def populate_expense_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Helper to add one full year split into quarters
    def add_year(company_id: str, account_id: str, year: int, total: float):
        # naive even/near-even split with some random cents to look realistic
        base = total / 4.0
        q_values = [round(base + random.uniform(-0.3, 0.3), 2) for _ in range(3)]
        q4 = round(total - sum(q_values), 2)
        q_values.append(q4)
        for q, amt in enumerate(q_values, start=1):
            cur.execute(
                "INSERT OR REPLACE INTO sgna_expenses_quarterly"
                "(company_id, account_id, fiscal_year, fiscal_quarter, amount_million)"
                " VALUES (?, ?, ?, ?, ?);",
                (company_id, account_id, year, q, amt),
            )

    # --- Relevant rows for question ---
    add_year("UA", "RENT", 2015, 83.0)
    add_year("UA", "RENT", 2016, 109.0)

    # --- Distractor data ---
    # UA other accounts & years
    for yr in (2014, 2017):
        add_year("UA", "RENT", yr, random.uniform(60, 120))
    for yr in (2015, 2016):
        add_year("UA", "SAL", yr, random.uniform(400, 550))
        add_year("UA", "MKT", yr, random.uniform(200, 300))

    # Competitor companies
    for comp in ("NKE", "ADD"):
        for yr in (2014, 2015, 2016):
            add_year(comp, "RENT", yr, random.uniform(100, 200))
            add_year(comp, "SAL", yr, random.uniform(600, 900))
            add_year(comp, "MKT", yr, random.uniform(250, 450))

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be saved.",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    output_path = Path(args.output).expanduser().resolve()
    if not output_path.parent.exists():
        os.makedirs(output_path.parent, exist_ok=True)

    # (Re)create database from scratch
    if output_path.exists():
        output_path.unlink()

    conn = sqlite3.connect(str(output_path))
    try:
        create_schema(conn)
        insert_reference_data(conn)
        populate_expense_data(conn)
        print(f"Augmented synthetic DB created at {output_path}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
