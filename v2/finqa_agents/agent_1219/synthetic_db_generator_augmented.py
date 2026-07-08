import argparse
import os
import sqlite3
from typing import List, Tuple

# -----------------------------------------------------------------------------
# Synthetic Finance Database (Augmented Version)
# -----------------------------------------------------------------------------
# The augmented schema adds realistic complexity compared to the minimal version
# used previously.  It introduces the following relational structure:
#   1. categories        – master list of unique financial line-items
#   2. statements        – one row per (year, statement_type)
#   3. line_items        – amounts for every (statement, category)
#   4. category_synonyms – alternative spellings the agent might encounter
#
# The essential facts required to answer the original question
#   "What was the percent of the cash provided by operating activities?"
# remain embedded, but they are now hidden among many irrelevant rows so that an
# agent must navigate a noisier environment.
# -----------------------------------------------------------------------------

DB_DEFAULT_PATH = "synthetic_finance.db"

# -----------------------------------------------------------------------------
# Deterministic helper functions so that regeneration always yields the same
# values (besides the few hard-coded ones we truly care about).
# -----------------------------------------------------------------------------

def pseudo_random_amount(base: float, year_offset: int, volatility: float = 0.1) -> float:
    """Deterministic pseudo-random amount based on a base value & year offset."""
    # Very small linear drift plus a sine component gives realistic looking data
    import math

    drift = base * 0.03 * year_offset  # 3 % drift per year
    cycle = base * volatility * math.sin(year_offset)  # some variability
    return round(base + drift + cycle, 2)


# -----------------------------------------------------------------------------
# Database creation routines
# -----------------------------------------------------------------------------

CATEGORY_NAMES: List[str] = [
    "cash provided by operating activities",
    "cash used in investing activities",
    "dividends paid",
    "free cash flow",
    "net income",
    "operating revenues",
    "total assets",
    "total liabilities",
    "shareholders' equity",
]

# (synonym, canonical_name)
CATEGORY_SYNONYMS: List[Tuple[str, str]] = [
    ("operating cash flow", "cash provided by operating activities"),
    ("CFO", "cash provided by operating activities"),
    ("CapEx", "cash used in investing activities"),
]

STATEMENT_TYPES = ["cashflow", "income", "balance_sheet"]
YEARS = list(range(2004, 2011))  # 2004-2010 inclusive

# Hard-coded TRUE amounts for the line-item of interest (CFO)
TRUE_CFO_BY_YEAR = {
    2006: 2880.0,
    2007: 3277.0,
    2008: 4070.0,
}


def create_tables(cur: sqlite3.Cursor):
    cur.executescript(
        """
        CREATE TABLE categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE statements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            statement_type TEXT NOT NULL,
            UNIQUE(year, statement_type)
        );

        CREATE TABLE line_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            statement_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            FOREIGN KEY(statement_id) REFERENCES statements(id),
            FOREIGN KEY(category_id) REFERENCES categories(id),
            UNIQUE(statement_id, category_id)
        );

        CREATE TABLE category_synonyms (
            synonym TEXT PRIMARY KEY,
            canonical_name TEXT NOT NULL,
            FOREIGN KEY(canonical_name) REFERENCES categories(name)
        );
        """
    )

    # Helpful index for queries that filter by category name frequently
    cur.execute("CREATE INDEX idx_line_items_category ON line_items(category_id);")


def populate_master_data(cur: sqlite3.Cursor):
    # Insert categories
    cur.executemany("INSERT INTO categories (name) VALUES (?)", [(n,) for n in CATEGORY_NAMES])

    # Insert category synonyms
    cur.executemany(
        "INSERT INTO category_synonyms (synonym, canonical_name) VALUES (?, ?)",
        CATEGORY_SYNONYMS,
    )

    # Insert statements for every year & type
    for year in YEARS:
        for stmt_type in STATEMENT_TYPES:
            cur.execute(
                "INSERT INTO statements (year, statement_type) VALUES (?, ?)",
                (year, stmt_type),
            )


def insert_line_items(cur: sqlite3.Cursor):
    # Build map: (year, statement_type) -> statement_id
    cur.execute("SELECT id, year, statement_type FROM statements")
    stmt_map = {(row[1], row[2]): row[0] for row in cur.fetchall()}

    # Build map: category name -> category id
    cur.execute("SELECT id, name FROM categories")
    cat_map = {row[1]: row[0] for row in cur.fetchall()}

    rows: List[Tuple[int, int, float]] = []  # (statement_id, category_id, amount)

    for year in YEARS:
        for stmt_type in STATEMENT_TYPES:
            statement_id = stmt_map[(year, stmt_type)]

            for cat_name in CATEGORY_NAMES:
                category_id = cat_map[cat_name]

                # Determine amount
                if stmt_type == "cashflow" and cat_name == "cash provided by operating activities":
                    amount = TRUE_CFO_BY_YEAR.get(year)
                    if amount is None:
                        # Generate a plausible amount for other years
                        base = 2500.0  # base value before 2006
                        year_offset = year - 2004
                        amount = pseudo_random_amount(base, year_offset, volatility=0.12)
                else:
                    # Generate noisy but plausible data for all other combinations
                    base_lookup = {
                        "cash used in investing activities": -2000.0,
                        "dividends paid": -400.0,
                        "free cash flow": 500.0,
                        "net income": 1500.0,
                        "operating revenues": 10000.0,
                        "total assets": 50000.0,
                        "total liabilities": 30000.0,
                        "shareholders' equity": 20000.0,
                    }
                    base = base_lookup.get(cat_name, 1000.0)
                    # Slightly different volatility for balance sheet vs income
                    vol = 0.05 if stmt_type == "balance_sheet" else 0.15
                    amount = pseudo_random_amount(base, year - 2004, volatility=vol)

                rows.append((statement_id, category_id, amount))

    # Bulk insert
    cur.executemany(
        "INSERT INTO line_items (statement_id, category_id, amount) VALUES (?, ?, ?)", rows
    )


# -----------------------------------------------------------------------------
# Entrypoint
# -----------------------------------------------------------------------------

def create_database(db_path: str):
    # Delete old DB for idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Build schema & populate data
    create_tables(cur)
    populate_master_data(cur)
    insert_line_items(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output", default=DB_DEFAULT_PATH, help="Path where SQLite DB will be created"
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
