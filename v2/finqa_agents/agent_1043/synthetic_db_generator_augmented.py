import argparse
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
--------------------------------------------------
Creates a *richer* synthetic SQLite database that models a multi-table
financial-reporting environment.  It preserves the core facts required to
answer the question about Cadence’s goodwill balance growth (2016 → 2017)
while adding:
  • Multiple companies
  • Multiple account types
  • Separate tables for companies, statements, accounts, balances
  • Irrelevant (distractor) rows meant to increase reasoning complexity
The target SQLite file is written to the path supplied by --output (defaults
to "synthetic_finance.db").
"""

###############################################################################
# DATA TO BE INSERTED
###############################################################################

COMPANIES = [
    (1, "Cadence Design Systems"),
    (2, "Acme Corp"),
    (3, "Globex Corporation"),
]

ACCOUNTS = [
    (1, "Goodwill"),
    (2, "Intangible Assets"),
    (3, "Cash and Cash Equivalents"),
]

# financial_statements: (statement_id, company_id, fiscal_year, statement_date)
FINANCIAL_STATEMENTS = [
    # Cadence (the company of interest)
    (1, 1, 2015, "2015-12-31"),
    (2, 1, 2016, "2016-12-31"),
    (3, 1, 2017, "2017-12-30"),
    (4, 1, 2018, "2018-12-29"),
    # Other companies — distractors
    (5, 2, 2016, "2016-12-31"),
    (6, 2, 2017, "2017-12-31"),
    (7, 3, 2016, "2016-12-25"),
    (8, 3, 2017, "2017-12-28"),
]

# Core account_balances rows needed for the answer
ACCOUNT_BALANCES = [
    # (statement_id, account_id, amount_thousands)
    (2, 1, 572_764),   # Cadence 2016 Goodwill
    (3, 1, 666_009),   # Cadence 2017 Goodwill
]

# Add distractor balances for other accounts, years, and companies
random.seed(42)
for stmt_id, comp_id, year, _ in FINANCIAL_STATEMENTS:
    # Skip the two factual goodwill rows already inserted
    if (stmt_id, 1) in {(2, 1), (3, 1)}:
        continue

    # Random goodwill values for noise
    goodwill_noise = random.randint(100_000, 900_000)
    ACCOUNT_BALANCES.append((stmt_id, 1, goodwill_noise))

    # Other account types
    intangible_assets = random.randint(10_000, 300_000)
    cash_bal = random.randint(5_000, 150_000)

    ACCOUNT_BALANCES.extend([
        (stmt_id, 2, intangible_assets),
        (stmt_id, 3, cash_bal),
    ])

###############################################################################
# DB BUILD LOGIC
###############################################################################

def build_db(db_path: Path):
    """Create the SQLite DB with schema + synthetic data."""
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # Drop previous schema (idempotency)
        cur.executescript(
            """
            DROP TABLE IF EXISTS account_balances;
            DROP TABLE IF EXISTS financial_statements;
            DROP TABLE IF EXISTS accounts;
            DROP TABLE IF EXISTS companies;
            """
        )

        # Create tables
        cur.execute(
            """
            CREATE TABLE companies (
                company_id     INTEGER PRIMARY KEY,
                company_name   TEXT NOT NULL
            )
            """
        )

        cur.execute(
            """
            CREATE TABLE accounts (
                account_id   INTEGER PRIMARY KEY,
                account_name TEXT NOT NULL
            )
            """
        )

        cur.execute(
            """
            CREATE TABLE financial_statements (
                statement_id   INTEGER PRIMARY KEY,
                company_id     INTEGER NOT NULL,
                fiscal_year    INTEGER NOT NULL,
                statement_date TEXT NOT NULL,
                FOREIGN KEY (company_id) REFERENCES companies(company_id)
            )
            """
        )

        cur.execute(
            """
            CREATE TABLE account_balances (
                statement_id     INTEGER NOT NULL,
                account_id       INTEGER NOT NULL,
                amount_thousands REAL NOT NULL,
                FOREIGN KEY (statement_id) REFERENCES financial_statements(statement_id),
                FOREIGN KEY (account_id)   REFERENCES accounts(account_id)
            )
            """
        )

        # Populate tables
        cur.executemany("INSERT INTO companies VALUES (?, ?)", COMPANIES)
        cur.executemany("INSERT INTO accounts  VALUES (?, ?)", ACCOUNTS)
        cur.executemany("INSERT INTO financial_statements VALUES (?, ?, ?, ?)", FINANCIAL_STATEMENTS)
        cur.executemany("INSERT INTO account_balances VALUES (?, ?, ?)", ACCOUNT_BALANCES)

        conn.commit()

###############################################################################
# MAIN ENTRY-POINT
###############################################################################

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    build_db(db_path)
    print(f"Augmented synthetic database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
