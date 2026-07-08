import argparse
import os
import random
import sqlite3
from typing import List, Tuple

"""
Augmented Synthetic Database Generator
--------------------------------------
This script builds a substantially richer SQLite database that models a
multi-table financial data warehouse.  Although the target question only
requires the working-capital figures for 2011 & 2012, the additional tables
and rows introduce noise and potential pitfalls for autonomous agents.

Schema Overview
===============
1. items
   • item_id   INTEGER PRIMARY KEY
   • name      TEXT UNIQUE NOT NULL            (e.g., "working capital")

2. fiscal_years
   • year      INTEGER PRIMARY KEY             (e.g., 2012)
   • reporting_currency TEXT NOT NULL          (e.g., "USD")

3. balance_sheet_amounts
   • year      INTEGER                         ↳ fiscal_years(year)
   • item_id   INTEGER                         ↳ items(item_id)
   • segment   TEXT DEFAULT "consolidated"     (adds an extra join hop)
   • amount    REAL NOT NULL                  (amount in millions)
   • PRIMARY KEY (year, item_id, segment)

4. income_statement_amounts   (noise, not required for the answer)
5. cash_flow_statement_amounts (noise)

The generator intentionally populates many irrelevant rows (different years,
items, segments) to make the environment harder.  Nevertheless, the crucial
facts remain present and consistent:
  working capital 2011 = 946.9
  working capital 2012 = 1079.8
"""

# ---------------------------------------------------------------------------
# Helper data ----------------------------------------------------------------

CORE_ITEMS = [
    "cash and cash equivalents",
    "trade and other accounts receivable",
    "finance receivables",
    "contract receivables",
    "inventories",
    "other current assets",
    "total current assets",
    "notes payable",
    "accounts payable",
    "other current liabilities",
    "total current liabilities",
    "working capital",
    # Irrelevant extras
    "gross profit",
    "operating income",
    "net income",
]

YEARS = list(range(2008, 2016))  # 8 years of data (2008-2015 inclusive)
SEGMENTS = ["consolidated", "north america", "europe", "asia"]

# Hard-coded truth values for working capital (only consolidated segment)
WORKING_CAPITAL_TRUTH = {
    2011: 946.9,
    2012: 1079.8,
}

# ---------------------------------------------------------------------------
# Data generation routines ---------------------------------------------------

def _random_amount() -> float:
    """Return a random yet plausible financial amount (in millions)."""
    return round(random.uniform(50.0, 1500.0), 1)


def _insert_many(cur: sqlite3.Cursor, table: str, columns: List[str], rows: List[Tuple]):
    placeholders = ", ".join(["?"] * len(columns))
    col_names = ", ".join(columns)
    cur.executemany(f"INSERT INTO {table} ({col_names}) VALUES ({placeholders})", rows)


# ---------------------------------------------------------------------------
# Main generator -------------------------------------------------------------

def generate_augmented_db(db_path: str):
    # Fresh start
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable foreign-key support
    cur.execute("PRAGMA foreign_keys = ON;")

    # ------------------------------------------------------------------
    # Create schema
    # ------------------------------------------------------------------

    cur.execute(
        """
        CREATE TABLE items (
            item_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE fiscal_years (
            year               INTEGER PRIMARY KEY,
            reporting_currency TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE balance_sheet_amounts (
            year     INTEGER NOT NULL,
            item_id  INTEGER NOT NULL,
            segment  TEXT DEFAULT 'consolidated',
            amount   REAL NOT NULL,
            PRIMARY KEY (year, item_id, segment),
            FOREIGN KEY (year)    REFERENCES fiscal_years(year),
            FOREIGN KEY (item_id) REFERENCES items(item_id)
        );
        """
    )

    # Additional (noise) tables -------------------------------------
    cur.execute(
        """
        CREATE TABLE income_statement_amounts (
            year     INTEGER NOT NULL,
            item_id  INTEGER NOT NULL,
            amount   REAL NOT NULL,
            PRIMARY KEY (year, item_id),
            FOREIGN KEY (year)    REFERENCES fiscal_years(year),
            FOREIGN KEY (item_id) REFERENCES items(item_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE cash_flow_statement_amounts (
            year     INTEGER NOT NULL,
            item_id  INTEGER NOT NULL,
            amount   REAL NOT NULL,
            PRIMARY KEY (year, item_id),
            FOREIGN KEY (year)    REFERENCES fiscal_years(year),
            FOREIGN KEY (item_id) REFERENCES items(item_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate dimension tables
    # ------------------------------------------------------------------

    _insert_many(cur, "items", ["name"], [(name,) for name in CORE_ITEMS])
    _insert_many(cur, "fiscal_years", ["year", "reporting_currency"], [(y, "USD") for y in YEARS])

    # Build a lookup from item name to id for convenience
    cur.execute("SELECT item_id, name FROM items")
    item_lookup = {name: item_id for item_id, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # Populate fact tables
    # ------------------------------------------------------------------

    rows_bs = []
    rows_is = []
    rows_cf = []

    for year in YEARS:
        for item_name in CORE_ITEMS:
            item_id = item_lookup[item_name]

            # Determine amount for balance sheet
            if item_name == "working capital" and year in WORKING_CAPITAL_TRUTH:
                amount_cons = WORKING_CAPITAL_TRUTH[year]
            else:
                amount_cons = _random_amount()

            # Insert consolidated segment always
            rows_bs.append((year, item_id, "consolidated", amount_cons))

            # For noise: insert regional segments with random data
            for seg in SEGMENTS[1:]:  # skip "consolidated"
                rows_bs.append((year, item_id, seg, _random_amount()))

            # Income statement & cash-flow noise
            rows_is.append((year, item_id, _random_amount()))
            rows_cf.append((year, item_id, _random_amount()))

    _insert_many(cur, "balance_sheet_amounts", ["year", "item_id", "segment", "amount"], rows_bs)
    _insert_many(cur, "income_statement_amounts", ["year", "item_id", "amount"], rows_is)
    _insert_many(cur, "cash_flow_statement_amounts", ["year", "item_id", "amount"], rows_cf)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI Entrypoint -------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure reproducibility to some extent
    random.seed(42)

    generate_augmented_db(args.output)
    print(f"Augmented synthetic database created at '{args.output}'.")