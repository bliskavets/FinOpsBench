import argparse
import sqlite3
import os
import random

"""
Augmented synthetic database generator
-------------------------------------
This version of the database is deliberately more complex than the minimal
one.  The information required to answer the task (MSRS balances for 2008 and
2007) is now hidden inside a realistic balance-sheet schema together with a
lot of distracting but plausible looking data.

Schema Overview
===============
1. accounts
   id   INTEGER  – primary key
   name TEXT     – unique name of the balance-sheet account (e.g. "Mortgage Servicing Rights")
   category TEXT – high-level bucket (Assets, Liabilities, Equity)

2. yearly_balances
   account_id INTEGER  – FK → accounts.id
   year       INTEGER  – fiscal year
   amount_billion REAL – closing balance at year-end, in **billions** of USD
   PRIMARY KEY (account_id, year)

3. quarterly_balances
   account_id INTEGER – FK → accounts.id
   year       INTEGER
   quarter    INTEGER – 1,2,3,4
   amount_billion REAL – **billions** USD (created only for distraction)
   PRIMARY KEY (account_id, year, quarter)

4. hybrid_instruments
   year INTEGER PRIMARY KEY
   unpaid_principal_billion REAL
   fair_value_billion REAL

Only the rows in `yearly_balances` for the account   "Mortgage Servicing Rights"
(MSRS) and years 2007 & 2008 are relevant to the task, yet the surrounding data
makes the environment less trivial.
"""

# ---------------------------------------------------------------------------
# Helper – random but deterministic numbers for distraction rows
# ---------------------------------------------------------------------------
RNG = random.Random(42)  # deterministic seed so DB is reproducible

def _rand_amount(min_val: float, max_val: float) -> float:
    """Return a random float rounded to one decimal within the given range."""
    return round(RNG.uniform(min_val, max_val), 1)

# ---------------------------------------------------------------------------
# Database builder
# ---------------------------------------------------------------------------

def build_db(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Drop existing tables for idempotency
    cur.executescript(
        """
        DROP TABLE IF EXISTS quarterly_balances;
        DROP TABLE IF EXISTS yearly_balances;
        DROP TABLE IF EXISTS hybrid_instruments;
        DROP TABLE IF EXISTS accounts;
        """
    )

    # Create tables
    cur.executescript(
        """
        CREATE TABLE accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            category TEXT NOT NULL
        );

        CREATE TABLE yearly_balances (
            account_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            amount_billion REAL NOT NULL,
            PRIMARY KEY (account_id, year),
            FOREIGN KEY (account_id) REFERENCES accounts(id)
        );

        CREATE TABLE quarterly_balances (
            account_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            quarter INTEGER NOT NULL CHECK(quarter BETWEEN 1 AND 4),
            amount_billion REAL NOT NULL,
            PRIMARY KEY (account_id, year, quarter),
            FOREIGN KEY (account_id) REFERENCES accounts(id)
        );

        CREATE TABLE hybrid_instruments (
            year INTEGER PRIMARY KEY,
            unpaid_principal_billion REAL NOT NULL,
            fair_value_billion REAL NOT NULL
        );
        """
    )

    # ---------------------------------------------------------------------
    # Populate `accounts`
    # ---------------------------------------------------------------------
    account_names = [
        ("Mortgage Servicing Rights", "Assets"),      # <— the key account we need
        ("Trading Assets", "Assets"),
        ("Deposits", "Liabilities"),
        ("Loans", "Assets"),
        ("Hybrid Financial Instruments", "Liabilities"),
        ("Non-Structured Liabilities", "Liabilities"),
        ("Goodwill", "Assets"),
        ("Common Stock", "Equity"),
        ("Preferred Stock", "Equity"),
    ]
    cur.executemany("INSERT INTO accounts (name, category) VALUES (?, ?)", account_names)

    # Fetch account IDs back into a dict for convenience
    cur.execute("SELECT id, name FROM accounts")
    account_id_map = {name: acc_id for acc_id, name in cur.fetchall()}

    # ---------------------------------------------------------------------
    # Populate `yearly_balances` – lots of noise, plus the two MSRS rows
    # ---------------------------------------------------------------------
    yearly_rows = []
    for year in [2006, 2007, 2008, 2009]:
        for name, _cat in account_names:
            # If MSRS and year is 2007/2008 – insert the *true* values
            if name == "Mortgage Servicing Rights" and year in (2007, 2008):
                true_val = 8.4 if year == 2007 else 5.7
                yearly_rows.append((account_id_map[name], year, true_val))
            else:
                # Random but stable distractor numbers
                low, high = (0.5, 20.0) if _cat == "Assets" else (1.0, 40.0)
                yearly_rows.append((account_id_map[name], year, _rand_amount(low, high)))

    cur.executemany(
        "INSERT INTO yearly_balances (account_id, year, amount_billion) VALUES (?, ?, ?)",
        yearly_rows,
    )

    # ---------------------------------------------------------------------
    # Populate `quarterly_balances` only as distraction – not required
    # ---------------------------------------------------------------------
    quarterly_rows = []
    for year in [2007, 2008]:
        for q in range(1, 5):
            # Random quarterly MSRS values that roughly roll up to the yearly amount
            msrs_base = 2.0 if year == 2007 else 1.4  # simple heuristic
            quarterly_rows.append((account_id_map["Mortgage Servicing Rights"], year, q, msrs_base + (q * 0.1)))
            # Add some other accounts too
            quarterly_rows.append((account_id_map["Trading Assets"], year, q, _rand_amount(3, 12)))
            quarterly_rows.append((account_id_map["Deposits"], year, q, _rand_amount(15, 40)))

    cur.executemany(
        "INSERT INTO quarterly_balances (account_id, year, quarter, amount_billion) VALUES (?, ?, ?, ?)",
        quarterly_rows,
    )

    # ---------------------------------------------------------------------
    # Populate `hybrid_instruments` – purely for noise
    # ---------------------------------------------------------------------
    cur.executemany(
        "INSERT INTO hybrid_instruments (year, unpaid_principal_billion, fair_value_billion) VALUES (?, ?, ?)",
        [
            (2007, 10.0, 10.46),
            (2008, 11.9, 10.0),
            (2009, 12.5, 12.2),
        ],
    )

    conn.commit()

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB with multiple tables & distractors.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure output directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    # Build DB
    with sqlite3.connect(args.output) as conn:
        build_db(conn)

    print(f"Augmented synthetic finance DB created at: {args.output}")

if __name__ == "__main__":
    main()
