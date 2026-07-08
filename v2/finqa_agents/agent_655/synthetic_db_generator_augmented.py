import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a richer, more distractive SQLite database that still contains all
information required to answer the question:

    "In 2018 what was the percent of the net cash used for financing
     activities used for the purchase of common stock?"

Compared with the minimal database, this version introduces:
• A table of fiscal years (meta table).
• A table of financing **categories** (e.g. Equity, Debt, Share-Repurchases …).
• A mapping table that aggregates cash amounts by (year, category).
• A granular transaction-level table (dozens of rows) that sums to the
  category totals, adding noise and potential traps for an agent.
• Additional years (2016, 2017, 2019, 2020) and unrelated categories /
  transactions so the agent must precisely filter data for 2018 and the
  relevant category.

Schema (augmented):
1. fiscal_years
   – year INTEGER PRIMARY KEY
   – commentary TEXT               -- random narrative text, purely distractive

2. financing_categories
   – category_id INTEGER PRIMARY KEY AUTOINCREMENT
   – category_name TEXT UNIQUE     -- e.g. "dividends", "share_repurchases" …

3. financing_category_amounts      -- aggregated per year & category (one row)
   – year INTEGER
   – category_id INTEGER
   – amount REAL                   -- positive number (absolute value, in M$)
   PRIMARY KEY (year, category_id)
   FOREIGN KEY (year)         REFERENCES fiscal_years(year)
   FOREIGN KEY (category_id)  REFERENCES financing_categories(category_id)

4. financing_transactions          -- fine-grained rows (many per category)
   – txn_id INTEGER PRIMARY KEY AUTOINCREMENT
   – year INTEGER
   – category_id INTEGER
   – description TEXT
   – amount REAL                  -- signed: negative = cash outflow, positive in-flow
   FOREIGN KEY (year)        REFERENCES fiscal_years(year)
   FOREIGN KEY (category_id) REFERENCES financing_categories(category_id)

The agent will have to:
  (a) find 2018 total net cash used for financing (stored in fiscal_years via
      some commentary string or via a dedicated helper tool later), and
  (b) obtain either the category aggregate or sum the granular transactions
      for the "share_repurchases" category, then compute the percentage.

We purposefully include misleading categories (e.g., "share_issuance",
"equity_incentives"), extra buy-back transactions from other years, and a mix
of positive & negative signs to ensure robust reasoning.
"""

# ---------------------------------------------------------------------------
# Data preparation helpers
# ---------------------------------------------------------------------------

def _exec_many(cur: sqlite3.Cursor, stmt: str, rows: List[Tuple]):
    """Wrapper around executemany for brevity."""
    cur.executemany(stmt, rows)

# ---------------------------------------------------------------------------


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executescript(
        """
        DROP TABLE IF EXISTS financing_transactions;
        DROP TABLE IF EXISTS financing_category_amounts;
        DROP TABLE IF EXISTS financing_categories;
        DROP TABLE IF EXISTS fiscal_years;

        CREATE TABLE fiscal_years (
            year INTEGER PRIMARY KEY,
            total_net_cash_financing REAL,  -- signed (negative = cash used)
            commentary TEXT
        );

        CREATE TABLE financing_categories (
            category_id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name TEXT UNIQUE
        );

        CREATE TABLE financing_category_amounts (
            year INTEGER,
            category_id INTEGER,
            amount REAL,
            PRIMARY KEY (year, category_id),
            FOREIGN KEY (year) REFERENCES fiscal_years(year),
            FOREIGN KEY (category_id) REFERENCES financing_categories(category_id)
        );

        CREATE TABLE financing_transactions (
            txn_id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER,
            category_id INTEGER,
            description TEXT,
            amount REAL,
            FOREIGN KEY (year) REFERENCES fiscal_years(year),
            FOREIGN KEY (category_id) REFERENCES financing_categories(category_id)
        );
        """
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Data population (includes distractors)
# ---------------------------------------------------------------------------


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # 1. Fiscal-year level totals (signed net cash provided / used for financing)
    fiscal_rows = [
        (2016, -500.0, "Legacy baseline year – moderate share repurchases."),
        (2017, -650.3, "Adoption of new accounting standards affected cash-flow presentation."),
        (2018, -755.1, "Year of significant dividends and share buy-backs."),
        (2019, 1780.2, "KapStone acquisition financing inflow."),
        (2020, -1200.7, "COVID-19 year – defensive capital structure adjustments."),
    ]
    _exec_many(
        cur,
        "INSERT INTO fiscal_years (year, total_net_cash_financing, commentary) VALUES (?, ?, ?);",
        fiscal_rows,
    )

    # 2. Financing category master data
    categories = [
        "cash_dividends",
        "share_repurchases",   # <–– the one we care about
        "net_debt_activity",
        "share_issuance",
        "equity_incentives",
    ]
    _exec_many(
        cur,
        "INSERT INTO financing_categories (category_name) VALUES (?);",
        [(c,) for c in categories],
    )

    # Helper to fetch category_id quickly
    cur.execute("SELECT category_id, category_name FROM financing_categories;")
    cat_lookup = {name: cid for cid, name in cur.fetchall()}

    # 3. Aggregated category amounts – real numbers for 2018, distractors for others
    category_amount_rows = [
        # year, category_id, amount (absolute positive value)
        (2018, cat_lookup["cash_dividends"], 440.9),
        (2018, cat_lookup["share_repurchases"], 195.1),
        (2018, cat_lookup["net_debt_activity"], 120.1),
        # Additional years (arbitrary but plausible values)
        (2017, cat_lookup["cash_dividends"], 400.2),
        (2017, cat_lookup["share_repurchases"], 150.0),
        (2019, cat_lookup["share_repurchases"], 88.6),
        (2020, cat_lookup["share_repurchases"], 50.0),
    ]
    _exec_many(
        cur,
        "INSERT INTO financing_category_amounts (year, category_id, amount) VALUES (?, ?, ?);",
        category_amount_rows,
    )

    # 4. Granular transaction rows – 2018 share repurchases split into two parts
    txn_rows: List[Tuple] = []

    # 2018 – share repurchases (two transactions)
    txn_rows.extend(
        [
            (2018, cat_lookup["share_repurchases"], "Open-market buy-back tranche #1", -100.0),
            (2018, cat_lookup["share_repurchases"], "Accelerated share repurchase program", -95.1),
        ]
    )
    # 2018 – dividends (quarterly payments, negative amounts)
    txn_rows.extend(
        [
            (2018, cat_lookup["cash_dividends"], "Q1 Dividend", -110.0),
            (2018, cat_lookup["cash_dividends"], "Q2 Dividend", -110.0),
            (2018, cat_lookup["cash_dividends"], "Q3 Dividend", -110.0),
            (2018, cat_lookup["cash_dividends"], "Q4 Dividend", -110.9),
        ]
    )
    # 2018 – debt repayment (multiple notes)
    txn_rows.extend(
        [
            (2018, cat_lookup["net_debt_activity"], "Term-loan principal repayment", -70.0),
            (2018, cat_lookup["net_debt_activity"], "Revolver pay-down", -50.1),
        ]
    )

    # Distractive transactions for other years (mixture of inflow & outflow)
    txn_rows.extend(
        [
            (2017, cat_lookup["share_repurchases"], "Buy-back program phase II", -150.0),
            (2019, cat_lookup["share_repurchases"], "Misc replenishment", -88.6),
            (2019, cat_lookup["share_issuance"], "Equity issued for acquisition", 250.0),
            (2020, cat_lookup["share_repurchases"], "COVID defensive pause (small tranche)", -50.0),
        ]
    )

    _exec_many(
        cur,
        "INSERT INTO financing_transactions (year, category_id, description, amount) VALUES (?, ?, ?, ?);",
        txn_rows,
    )

    conn.commit()


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    # Ensure directory exists
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
