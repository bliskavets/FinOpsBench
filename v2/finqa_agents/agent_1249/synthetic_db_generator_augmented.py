import argparse
import random
import sqlite3
from pathlib import Path

"""
Augmented synthetic finance database generator
=============================================

Schema (more complex than the minimal version):
------------------------------------------------
1. companies
   - id INTEGER PRIMARY KEY
   - name TEXT NOT NULL UNIQUE
   - is_primary INTEGER DEFAULT 0            -- 1 if this is the focal company in the scenario

2. financial_items
   - id INTEGER PRIMARY KEY
   - name TEXT NOT NULL UNIQUE
   - category TEXT                            -- optional grouping (e.g. "Receivables", "Income")

3. company_financials
   - company_id INTEGER REFERENCES companies(id)
   - item_id    INTEGER REFERENCES financial_items(id)
   - year       INTEGER
   - amount     INTEGER                       -- stored in *thousands* of USD
   - PRIMARY KEY (company_id, item_id, year)

Design considerations
---------------------
*  The answer (ratio of reinsurance & premium receivables 2014 / 2013) is
   still stored, but the user must now discover:
     1) which company is the primary one (there is a flag for that),
     2) which financial item name to query,
     3) the amounts for both years,
     4) and finally compute the ratio.
*  Additional companies, financial items and many irrelevant rows are
   inserted to increase search space and distract naïve agents.
"""

PRIMARY_COMPANY_NAME = "Meridian Insurance Group"
RECEIVABLE_ITEM_NAME = "Reinsurance & Premium Receivables"


def build_db(db_path: Path):
    # ------------------------------------------------------------------
    # Connect / create DB
    # ------------------------------------------------------------------
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Drop existing objects (idempotency)
    # ------------------------------------------------------------------
    cur.execute("DROP TABLE IF EXISTS company_financials;")
    cur.execute("DROP TABLE IF EXISTS financial_items;")
    cur.execute("DROP TABLE IF EXISTS companies;")

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE companies (
            id          INTEGER PRIMARY KEY,
            name        TEXT NOT NULL UNIQUE,
            is_primary  INTEGER DEFAULT 0
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE financial_items (
            id        INTEGER PRIMARY KEY,
            name      TEXT NOT NULL UNIQUE,
            category  TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE company_financials (
            company_id  INTEGER,
            item_id     INTEGER,
            year        INTEGER,
            amount      INTEGER,
            PRIMARY KEY (company_id, item_id, year),
            FOREIGN KEY (company_id) REFERENCES companies(id),
            FOREIGN KEY (item_id)    REFERENCES financial_items(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate dimension tables
    # ------------------------------------------------------------------
    companies = [
        (1, PRIMARY_COMPANY_NAME, 1),  # primary company
        (2, "Global Insurance Holdings", 0),
        (3, "Apex Financial Services", 0),
    ]
    cur.executemany("INSERT INTO companies (id, name, is_primary) VALUES (?, ?, ?);", companies)

    financial_items = [
        (1, RECEIVABLE_ITEM_NAME, "Receivables"),
        (2, "Total Assets", "Balance Sheet"),
        (3, "Net Income", "Income Statement"),
        (4, "Loss Reserves", "Liabilities"),
        (5, "Investment Income", "Income Statement"),
    ]
    cur.executemany("INSERT INTO financial_items (id, name, category) VALUES (?, ?, ?);", financial_items)

    # ------------------------------------------------------------------
    # Helper look-ups
    # ------------------------------------------------------------------
    def item_id(name: str) -> int:
        return next(fid for fid, n, _ in financial_items if n == name)

    def company_id(name: str) -> int:
        return next(cid for cid, n, _ in companies if n == name)

    # ------------------------------------------------------------------
    # Populate fact table with lots of noise
    # ------------------------------------------------------------------
    random.seed(42)
    years = [2012, 2013, 2014, 2015]

    rows = []

    # Insert *true* data for the primary company & target item
    primary_cid = company_id(PRIMARY_COMPANY_NAME)
    receivable_iid = item_id(RECEIVABLE_ITEM_NAME)

    true_values = {
        2013: 29905,  # from original table (thousands USD)
        2014: 29497,
    }

    for yr, amt in true_values.items():
        rows.append((primary_cid, receivable_iid, yr, amt))

    # Add other years for primary company (noise)
    for yr in years:
        if yr in true_values:
            continue  # already inserted exact amounts
        noise_amt = random.randint(28000, 32000)
        rows.append((primary_cid, receivable_iid, yr, noise_amt))

    # Insert other items for primary company
    for iid, _, _ in financial_items:
        if iid == receivable_iid:
            continue
        for yr in years:
            amt = random.randint(10000, 100000)
            rows.append((primary_cid, iid, yr, amt))

    # Insert data for the *other* companies (irrelevant / distracting)
    other_company_ids = [cid for cid, _, _ in companies if cid != primary_cid]
    for cid in other_company_ids:
        for iid, _, _ in financial_items:
            for yr in years:
                amt = random.randint(5000, 120000)
                rows.append((cid, iid, yr, amt))

    cur.executemany(
        "INSERT INTO company_financials (company_id, item_id, year, amount) VALUES (?, ?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be saved (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_db(Path(args.output))


if __name__ == "__main__":
    main()
