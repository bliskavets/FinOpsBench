import argparse
import sqlite3
from pathlib import Path
import random
import string

"""
synthetic_db_generator_augmented.py
-----------------------------------
This *augmented* version of the database generator creates a substantially more
complex schema than the minimal one.  The goal is to make the reasoning path to
obtain the *ending allowance balance* figures for 2006 and 2007 less direct and
surrounded by distracting but realistic-looking financial data.

Key design decisions for added complexity:
1. Split the main information across multiple related tables (`accounts`,
   `allowance_balances`, and `allowance_movements`).
2. Introduce several additional tables that are **irrelevant** for answering the
   target question (e.g., `customers`, `vendor_receivables`, `derivative_contracts`).
   These tables emulate noise that could mislead an uninformed agent.
3. Populate the noise tables with a moderate amount of synthetic data so that
   naïve queries become more expensive.

The core information needed to compute the percentage change in the allowance
for doubtful accounts is still present, only now it is reachable through the
following hops:
   accounts  ->  allowance_balances (ending balances per year)

All monetary amounts continue to be stored in millions to remain faithful to
the original disclosure.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper utilities for generating synthetic/noise data
# ---------------------------------------------------------------------------

def _random_string(length: int = 8) -> str:
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=length))


def _generate_noise_rows(count: int, columns: int):
    """Yield tuples of random strings of given column length."""
    for _ in range(count):
        yield tuple(_random_string(10) for _ in range(columns))


# ---------------------------------------------------------------------------
# Core data reflecting the scenario
# ---------------------------------------------------------------------------

ACCOUNT_DATA = [
    # (account_id, account_name)
    (1, "Allowance for Doubtful Accounts"),
    (2, "Accrued Liabilities"),            # noise
    (3, "Warranty Reserve"),                # noise
]

# Balances for allowance account (account_id = 1)
# year, beginning, charged, deductions, ending
ALLOWANCE_RAW_ROWS = [
    (1, 2005, 47, 8, -9, 46),
    (1, 2006, 46, 17, -11, 52),
    (1, 2007, 52, 12, -17, 47),
]

# Add some irrelevant balances for other accounts/years
for year in (2005, 2006, 2007):
    # Accrued liabilities (account 2)
    ALLOWANCE_RAW_ROWS.append((2, year, random.randint(20, 40), random.randint(5, 10), -random.randint(1, 5), random.randint(25, 45)))
    # Warranty reserve (account 3)
    ALLOWANCE_RAW_ROWS.append((3, year, random.randint(10, 30), random.randint(1, 6), -random.randint(0, 4), random.randint(10, 35)))

# ---------------------------------------------------------------------------
# Database builder
# ---------------------------------------------------------------------------

def build_database(db_path: str = DEFAULT_DB_PATH):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # Ensure a clean slate
        cur.executescript(
            """
            DROP TABLE IF EXISTS derivative_contracts;
            DROP TABLE IF EXISTS vendor_receivables;
            DROP TABLE IF EXISTS customers;
            DROP TABLE IF EXISTS allowance_movements;
            DROP TABLE IF EXISTS allowance_balances;
            DROP TABLE IF EXISTS accounts;
            """
        )

        # Main tables -------------------------------------------------------
        cur.execute(
            """
            CREATE TABLE accounts (
                account_id      INTEGER PRIMARY KEY,
                account_name    TEXT NOT NULL UNIQUE
            )
            """
        )

        cur.execute(
            """
            CREATE TABLE allowance_balances (
                account_id          INTEGER,
                year                INTEGER,
                beginning_balance   REAL,
                ending_balance      REAL,
                PRIMARY KEY (account_id, year),
                FOREIGN KEY (account_id) REFERENCES accounts(account_id)
            )
            """
        )

        cur.execute(
            """
            CREATE TABLE allowance_movements (
                account_id  INTEGER,
                year        INTEGER,
                movement_type   TEXT,   -- 'charge' or 'deduction'
                amount      REAL,
                FOREIGN KEY (account_id, year) REFERENCES allowance_balances(account_id, year)
            )
            """
        )

        # Noise tables ------------------------------------------------------
        cur.execute(
            """
            CREATE TABLE customers (
                customer_id INTEGER PRIMARY KEY,
                customer_name TEXT,
                credit_rating TEXT
            )
            """
        )

        cur.execute(
            """
            CREATE TABLE vendor_receivables (
                vendor_id INTEGER,
                receivable_amount REAL,
                as_of_date TEXT
            )
            """
        )

        cur.execute(
            """
            CREATE TABLE derivative_contracts (
                contract_id INTEGER PRIMARY KEY,
                notional REAL,
                currency TEXT,
                maturity_date TEXT,
                fair_value REAL
            )
            """
        )

        # ------------------------------------------------------------------
        # Insert **core** data
        # ------------------------------------------------------------------
        cur.executemany("INSERT INTO accounts (account_id, account_name) VALUES (?, ?)", ACCOUNT_DATA)

        for row in ALLOWANCE_RAW_ROWS:
            account_id, year, beginning, charged, deductions, ending = row
            # Store beginning & ending balance in allowance_balances
            cur.execute(
                """INSERT INTO allowance_balances
                    (account_id, year, beginning_balance, ending_balance)
                   VALUES (?, ?, ?, ?)""",
                (account_id, year, beginning, ending),
            )

            # Store individual movements in allowance_movements
            cur.execute(
                """INSERT INTO allowance_movements
                    (account_id, year, movement_type, amount)
                   VALUES (?, ?, 'charge', ?)""",
                (account_id, year, charged),
            )
            cur.execute(
                """INSERT INTO allowance_movements
                    (account_id, year, movement_type, amount)
                   VALUES (?, ?, 'deduction', ?)""",
                (account_id, year, deductions),
            )

        # ------------------------------------------------------------------
        # Insert **noise** data
        # ------------------------------------------------------------------
        # Customers
        cur.executemany(
            "INSERT INTO customers (customer_id, customer_name, credit_rating) VALUES (?, ?, ?)",
            [(i, _random_string(12), random.choice(["AAA", "BBB", "CCC"])) for i in range(1, 51)],
        )

        # Vendor receivables (irrelevant but realistic)
        cur.executemany(
            "INSERT INTO vendor_receivables (vendor_id, receivable_amount, as_of_date) VALUES (?, ?, ?)",
            [(i, round(random.uniform(0.1, 3.0), 2), f"2025-0{random.randint(1,9)}-{random.randint(10,28)}") for i in range(1, 51)],
        )

        # Derivative contracts
        currencies = ["USD", "EUR", "JPY", "GBP"]
        cur.executemany(
            "INSERT INTO derivative_contracts (contract_id, notional, currency, maturity_date, fair_value) VALUES (?, ?, ?, ?, ?)",
            [
                (
                    i,
                    round(random.uniform(10, 500), 2),
                    random.choice(currencies),
                    f"202{random.randint(4,9)}-{random.randint(1,12):02d}-{random.randint(1,28):02d}",
                    round(random.uniform(-5, 5), 2),
                )
                for i in range(1, 101)
            ],
        )

        conn.commit()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument("--output", default=DEFAULT_DB_PATH, help="SQLite DB output path")
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
