import argparse
import sqlite3
import os
import random
from datetime import date, timedelta

"""
Synthetic Database Generator (augmented version)
----------------------------------------------
This script builds a *richer* SQLite database for the same financial scenario
but with additional tables, relationships and plenty of distractor data.  The
core information required to answer the question (beginning‐of‐period and
end‐of‐period cash balances for fiscal-year 2004) is present, yet hidden among
many other companies, fiscal periods, accounts and balances.

Schema (ER-style overview)
==========================
company                1 ──< fiscal_period  >── 1   account_balance  >── 1  account
                            (one-to-many)           (many-to-one)         ^
                                                                         |
account_type  1 ──< account  >─────────────────────────────────────────────┘

Table definitions
=================
company(
    id          INTEGER  PK,
    name        TEXT
)

fiscal_period(
    id          INTEGER  PK,
    company_id  INTEGER  FK → company(id),
    year        INTEGER,      -- e.g. 2004
    period_type TEXT,         -- e.g. 'ANNUAL', 'QUARTER'
    start_date  TEXT,         -- YYYY-MM-DD
    end_date    TEXT
)

account_type(
    id          INTEGER  PK,
    name        TEXT           -- e.g. 'Cash & Cash Equivalents'
)

account(
    id              INTEGER PK,
    company_id      INTEGER FK → company(id),
    account_type_id INTEGER FK → account_type(id),
    name            TEXT        -- free-form label
)

account_balance(
    id             INTEGER PK,
    account_id     INTEGER FK → account(id),
    fiscal_period_id INTEGER FK → fiscal_period(id),
    balance_type   TEXT,        -- 'BEGINNING' or 'END'
    amount         REAL
)

Why so many tables?
-------------------
The extended schema makes a direct “single-row lookup” impossible; instead one
must traverse multiple foreign-keys and correctly filter for:
    • the *right* company,
    • the *right* fiscal period (year 2004, period_type = 'ANNUAL'),
    • the *cash* account,
    • the *beginning* vs *end* balances.
Additionally we insert a significant amount of irrelevant (yet realistic)
noise rows for other companies, years, accounts, etc., so that a naïve agent
may easily be distracted.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def rand_date(start: date, end: date) -> str:
    """Return a random date between two dates as an ISO-string."""
    delta = end - start
    random_days = random.randint(0, delta.days)
    return (start + timedelta(days=random_days)).isoformat()


def insert_many(cur, sql, rows):
    """Small helper for bulk inserts."""
    cur.executemany(sql, rows)

# ---------------------------------------------------------------------------
# Main builder logic
# ---------------------------------------------------------------------------

def build_augmented_database(db_path: str):
    # Ensure folder exists
    os.makedirs(os.path.dirname(db_path) or '.', exist_ok=True)

    # Fresh DB
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ────────────────────────────────────────────────────────────────────
    # Create tables
    # ────────────────────────────────────────────────────────────────────
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE company (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE fiscal_period (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id  INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            period_type TEXT    NOT NULL,  -- 'ANNUAL' or 'QUARTER'
            start_date  TEXT    NOT NULL,
            end_date    TEXT    NOT NULL,
            FOREIGN KEY(company_id) REFERENCES company(id)
        );

        CREATE TABLE account_type (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE account (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id      INTEGER NOT NULL,
            account_type_id INTEGER NOT NULL,
            name            TEXT NOT NULL,
            FOREIGN KEY(company_id)      REFERENCES company(id),
            FOREIGN KEY(account_type_id) REFERENCES account_type(id)
        );

        CREATE TABLE account_balance (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            account_id       INTEGER NOT NULL,
            fiscal_period_id INTEGER NOT NULL,
            balance_type     TEXT    NOT NULL,  -- 'BEGINNING' | 'END'
            amount           REAL    NOT NULL,
            FOREIGN KEY(account_id)       REFERENCES account(id),
            FOREIGN KEY(fiscal_period_id) REFERENCES fiscal_period(id)
        );
        """
    )

    # ────────────────────────────────────────────────────────────────────
    # Populate reference data
    # ────────────────────────────────────────────────────────────────────
    account_types = [
        ('Cash & Cash Equivalents',),
        ('Accounts Receivable',),
        ('Inventory',),
        ('Property, Plant & Equipment',),
    ]
    insert_many(cur, "INSERT INTO account_type(name) VALUES (?)", account_types)

    # Companies (the first one is the company from the scenario)
    companies = [
        ('Federal Realty Investment Trust',),  # Our real company
        ('Centennial Retail Group',),
        ('Northern Manufacturing Inc',),
        ('BlueRiver Logistics LLC',),
    ]
    insert_many(cur, "INSERT INTO company(name) VALUES (?)", companies)

    # Resolve company IDs
    cur.execute("SELECT id, name FROM company")
    company_ids = {name: cid for cid, name in cur.fetchall()}

    # Fiscal periods (annual for 2003-2006 plus some quarters)
    for comp_name, cid in company_ids.items():
        # annual periods 2003-2006
        for yr in range(2003, 2007):
            start_d = f"{yr}-01-01"
            end_d   = f"{yr}-12-31"
            cur.execute(
                """INSERT INTO fiscal_period(company_id, year, period_type, start_date, end_date)
                     VALUES (?, ?, 'ANNUAL', ?, ?)""",
                (cid, yr, start_d, end_d)
            )
        # add some random quarters as noise
        for q in range(1, 5):
            start_month = 1 + (q - 1) * 3
            end_month   = start_month + 2
            yr = 2004
            start_d = f"{yr}-{start_month:02d}-01"
            end_d   = f"{yr}-{end_month:02d}-30"
            cur.execute(
                """INSERT INTO fiscal_period(company_id, year, period_type, start_date, end_date)
                     VALUES (?, ?, 'QUARTER', ?, ?)""",
                (cid, yr, start_d, end_d)
            )

    # Account creation for each company & account_type
    cur.execute("SELECT id, name FROM account_type")
    account_type_ids = {name: aid for aid, name in cur.fetchall()}

    accounts_rows = []
    for comp_name, cid in company_ids.items():
        for at_name, aid in account_type_ids.items():
            acc_name = f"{at_name} ({comp_name})"
            accounts_rows.append((cid, aid, acc_name))
    insert_many(cur, "INSERT INTO account(company_id, account_type_id, name) VALUES (?, ?, ?)", accounts_rows)

    # Resolve account IDs for later use
    cur.execute("SELECT id, company_id, account_type_id FROM account")
    account_index = {}
    for acc_id, comp_id, at_id in cur.fetchall():
        account_index[(comp_id, at_id)] = acc_id

    # Fiscal period lookup
    cur.execute("SELECT id, company_id, year, period_type FROM fiscal_period")
    period_index = {}
    for fp_id, comp_id, yr, ptype in cur.fetchall():
        period_index[(comp_id, yr, ptype)] = fp_id

    # ────────────────────────────────────────────────────────────────────
    # Insert balances
    # ────────────────────────────────────────────────────────────────────
    random.seed(42)

    balance_rows = []

    for comp_name, cid in company_ids.items():
        for yr in range(2003, 2007):
            # BEGIN + END balances for each account type (random noise)
            for at_name, aid in account_type_ids.items():
                acc_id = account_index[(cid, aid)]
                fp_id  = period_index[(cid, yr, 'ANNUAL')]
                start_val = random.uniform(10_000, 200_000)
                end_val   = start_val * random.uniform(0.8, 1.2)
                balance_rows.append((acc_id, fp_id, 'BEGINNING', round(start_val, 2)))
                balance_rows.append((acc_id, fp_id, 'END',       round(end_val,   2)))

    # Now *overwrite* the specific cash values for our target company/year
    target_company_id = company_ids['Federal Realty Investment Trust']
    cash_type_id      = account_type_ids['Cash & Cash Equivalents']
    cash_account_id   = account_index[(target_company_id, cash_type_id)]
    fp_2004_id        = period_index[(target_company_id, 2004, 'ANNUAL')]

    # Remove existing random rows for that specific triplet to avoid duplicates
    cur.execute("""DELETE FROM account_balance WHERE account_id = ? AND fiscal_period_id = ?""",
                (cash_account_id, fp_2004_id))

    # Insert the *true* scenario numbers (note: amounts are in thousands USD)
    balance_rows.append((cash_account_id, fp_2004_id, 'BEGINNING', 34_968.0))
    balance_rows.append((cash_account_id, fp_2004_id, 'END',       30_475.0))

    # Bulk insert all rows collected so far
    insert_many(cur,
        """INSERT INTO account_balance(account_id, fiscal_period_id, balance_type, amount)
             VALUES (?, ?, ?, ?)""", balance_rows)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument("--output", default="synthetic_finance.db",
                        help="Path where the SQLite DB will be written (default: synthetic_finance.db)")
    args = parser.parse_args()

    build_augmented_database(args.output)


if __name__ == "__main__":
    main()
