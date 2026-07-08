import argparse
import sqlite3
from pathlib import Path
import random

"""
Synthetic Database Generator – Augmented Version
================================================
This script builds a *richer* SQLite database that still contains the facts
needed to compute the average return on cash & equivalents investments for
2013, but now spreads the information across several related tables and adds
irrelevant data meant to distract a naïve agent.

Schema Overview
---------------
1. accounts
   - account_id INTEGER PRIMARY KEY
   - account_name TEXT UNIQUE NOT NULL

2. balances
   - account_id INTEGER REFERENCES accounts(account_id)
   - year INTEGER
   - balance_usd_mn REAL          -- year-end balance (millions USD)
   - PRIMARY KEY (account_id, year)

3. income_categories
   - category_id INTEGER PRIMARY KEY
   - category_name TEXT UNIQUE NOT NULL

4. incomes
   - income_id INTEGER PRIMARY KEY AUTOINCREMENT
   - account_id INTEGER REFERENCES accounts(account_id)
   - category_id INTEGER REFERENCES income_categories(category_id)
   - year INTEGER
   - amount_usd_mn REAL           -- income for that year (millions USD)

While only a single figure from *balances* (Investment Portfolio, 2013) and a
single figure from *incomes* (InterestIncome, 2013) are strictly required, the
script populates additional rows for other accounts, categories and years to
increase complexity.
"""

# ---------------------------------------------------------------------------
# Helper data for seeding the DB
# ---------------------------------------------------------------------------

ACCOUNTS = [
    (1, "Operating Cash"),
    (2, "Investment Portfolio"),  # <-- this is the one relevant to the task
    (3, "Restricted Cash"),
    (4, "Capital Expenditures Fund"),
]

INCOME_CATEGORIES = [
    (1, "InterestIncome"),   # relevant
    (2, "FXGain"),           # noise
    (3, "DividendIncome"),   # noise
    (4, "RealizedGains"),    # noise
]

# Synthetic balances for years 2012-2015 (millions USD). For irrelevant
# accounts the numbers are random but plausible.
BALANCES = []
random.seed(42)
for acct_id, _ in ACCOUNTS:
    for yr in (2012, 2013, 2014, 2015):
        if acct_id == 2 and yr == 2013:
            # The *true* number required by the task
            BALANCES.append((acct_id, yr, 1642.1))
        else:
            # Generate some other numbers between 200 and 3000
            BALANCES.append((acct_id, yr, round(random.uniform(200, 3000), 1)))

# Synthetic income rows. Only one row (InterestIncome, 2013) matters.
INCOMES = []
for acct_id, _ in ACCOUNTS:
    for yr in (2012, 2013, 2014, 2015):
        for cat_id, cat_name in INCOME_CATEGORIES:
            if cat_id == 1 and acct_id == 2 and yr == 2013:
                # The *true* interest income used for the answer
                INCOMES.append((acct_id, cat_id, yr, 24.7))
            else:
                # Generate random income / loss between -50 and 150
                amt = round(random.uniform(-50, 150), 1)
                INCOMES.append((acct_id, cat_id, yr, amt))


# ---------------------------------------------------------------------------
# Main routine – build and populate the database
# ---------------------------------------------------------------------------

def build_db(db_path: str) -> None:
    """Create the SQLite database and populate it with the augmented schema."""

    # Ensure parent directory exists
    Path(db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable foreign keys for data integrity
    cur.execute("PRAGMA foreign_keys = ON;")

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS accounts (
            account_id   INTEGER PRIMARY KEY,
            account_name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS balances (
            account_id     INTEGER NOT NULL,
            year           INTEGER NOT NULL,
            balance_usd_mn REAL    NOT NULL,
            PRIMARY KEY (account_id, year),
            FOREIGN KEY (account_id) REFERENCES accounts(account_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS income_categories (
            category_id   INTEGER PRIMARY KEY,
            category_name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS incomes (
            income_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            account_id     INTEGER NOT NULL,
            category_id    INTEGER NOT NULL,
            year           INTEGER NOT NULL,
            amount_usd_mn  REAL    NOT NULL,
            FOREIGN KEY (account_id)  REFERENCES accounts(account_id),
            FOREIGN KEY (category_id) REFERENCES income_categories(category_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Insert seed data
    # ------------------------------------------------------------------

    cur.executemany("INSERT OR IGNORE INTO accounts VALUES (?, ?);", ACCOUNTS)
    cur.executemany("INSERT OR IGNORE INTO income_categories VALUES (?, ?);", INCOME_CATEGORIES)
    cur.executemany("INSERT OR REPLACE INTO balances VALUES (?, ?, ?);", BALANCES)

    cur.executemany(
        """
        INSERT INTO incomes (account_id, category_id, year, amount_usd_mn)
        VALUES (?, ?, ?, ?);
        """,
        INCOMES,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
