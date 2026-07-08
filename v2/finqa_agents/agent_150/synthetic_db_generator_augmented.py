import argparse
import os
import sqlite3
import random

"""
This *augmented* database generator builds on the minimal version created in
`synthetic_db_generator.py`.  It introduces additional, unrelated tables and
noise rows so that tool–calling agents have to reason through a more complex
schema and avoid distractors.  The correct information needed to answer the
question is still present, but it is now embedded in a realistic multi–table
financial-reporting structure.

Schema
------
1. company
       company_id INTEGER PRIMARY KEY
       name        TEXT

2. financial_account
       account_id   INTEGER PRIMARY KEY
       company_id   INTEGER  -- FK → company.company_id
       account_name TEXT
       account_type TEXT      -- e.g. ASSET / LIABILITY

3. year_end_balance
       company_id INTEGER  -- FK → company
       account_id INTEGER  -- FK → financial_account
       year       INTEGER
       balance_thousands INTEGER  -- Balance at 31-Dec of `year`
       PRIMARY KEY(company_id, account_id, year)

4. (Noise) quarterly_income
       company_id   INTEGER
       fiscal_year  INTEGER
       fiscal_quarter INTEGER
       revenue_thousands  INTEGER
       expense_thousands  INTEGER

Only tables 1–3 are required to compute the correct answer; the fourth is pure
noise.  The *Money Pool* account is stored as a LIABILITY because a negative
balance (parentheses) represents a payable.
"""

def create_augmented_db(db_path: str):
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE company(
            company_id INTEGER PRIMARY KEY,
            name TEXT NOT NULL
        );

        CREATE TABLE financial_account(
            account_id INTEGER PRIMARY KEY,
            company_id INTEGER NOT NULL,
            account_name TEXT NOT NULL,
            account_type TEXT NOT NULL,
            FOREIGN KEY(company_id) REFERENCES company(company_id)
        );

        CREATE TABLE year_end_balance(
            company_id INTEGER NOT NULL,
            account_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            balance_thousands INTEGER NOT NULL,
            PRIMARY KEY(company_id, account_id, year),
            FOREIGN KEY(company_id) REFERENCES company(company_id),
            FOREIGN KEY(account_id) REFERENCES financial_account(account_id)
        );

        -- Completely unrelated noise table
        CREATE TABLE quarterly_income(
            company_id INTEGER,
            fiscal_year INTEGER,
            fiscal_quarter INTEGER,
            revenue_thousands INTEGER,
            expense_thousands INTEGER
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate dimension tables
    # ------------------------------------------------------------------
    # Only one company is strictly necessary, but we will add a second to
    # mislead the agent.
    companies = [
        (1, "Entergy Arkansas"),
        (2, "Fictional Power Co.")
    ]
    cur.executemany("INSERT INTO company(company_id, name) VALUES (?, ?);", companies)

    # Financial accounts – mix of real + distractor
    accounts = [
        (101, 1, "Money Pool", "LIABILITY"),
        (102, 1, "Accounts Receivable", "ASSET"),
        (103, 1, "Inventory", "ASSET"),
        (104, 1, "Accounts Payable", "LIABILITY"),
        # Accounts for the second company (noise)
        (201, 2, "Money Pool", "LIABILITY"),
        (202, 2, "Accounts Receivable", "ASSET")
    ]
    cur.executemany(
        "INSERT INTO financial_account(account_id, company_id, account_name, account_type) "
        "VALUES (?, ?, ?, ?);",
        accounts
    )

    # ------------------------------------------------------------------
    # Populate year-end balances
    # ------------------------------------------------------------------
    # Correct Money Pool balances for Entergy Arkansas (company 1)
    money_pool_balances = {
        2013: 17531,
        2014: 2218,
        2015: -52742,
        2016: -51232,
    }

    balance_rows = [
        (1, 101, yr, bal) for yr, bal in money_pool_balances.items()
    ]

    # Add unrelated account balances (random numbers) for the same years
    random.seed(42)
    for year in (2013, 2014, 2015, 2016):
        balance_rows.extend([
            (1, 102, year, random.randint(10_000, 90_000)),  # A/R
            (1, 103, year, random.randint(5_000, 50_000)),   # Inventory
            (1, 104, year, -random.randint(10_000, 70_000)), # A/P
        ])

    # Balances for the second (noise) company, including its own "Money Pool"
    for year in (2013, 2014, 2015, 2016):
        balance_rows.append((2, 201, year, random.randint(-60_000, 60_000)))
        balance_rows.append((2, 202, year, random.randint(5_000, 80_000)))

    cur.executemany(
        "INSERT INTO year_end_balance(company_id, account_id, year, balance_thousands) "
        "VALUES (?, ?, ?, ?);",
        balance_rows
    )

    # ------------------------------------------------------------------
    # Populate noise: quarterly income for both companies (2013-2016, Q1-Q4)
    # ------------------------------------------------------------------
    income_rows = []
    for comp_id in (1, 2):
        for yr in range(2013, 2017):
            for q in range(1, 5):
                revenue = random.randint(50_000, 200_000)
                expense = random.randint(30_000, 150_000)
                income_rows.append((comp_id, yr, q, revenue, expense))
    cur.executemany(
        "INSERT INTO quarterly_income(company_id, fiscal_year, fiscal_quarter, revenue_thousands, expense_thousands) "
        "VALUES (?, ?, ?, ?, ?);",
        income_rows
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved")
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
