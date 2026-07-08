import argparse
import sqlite3
import random
from datetime import datetime, timedelta

"""
Augmented synthetic DB generator (fixed)
---------------------------------------
Previous version crashed because it attempted to insert into the column
`exchange_id` while an *old* stock_prices table – created by the minimal
DB generator – was still present on disk.  The `CREATE TABLE IF NOT EXISTS`
statement keeps the old (incompatible) schema, so the insert failed.

Fix:
  • Explicitly DROP the potentially-existing tables before recreating the
    augmented schema.  This guarantees a fresh, correct schema every time
    the script is executed, regardless of whether a minimal DB already
    exists at the same path.
"""

###############################################################################
# Helper utilities
###############################################################################

def _drop_legacy_tables(conn: sqlite3.Connection):
    """Remove any tables that might have been created by the *minimal* generator
    so that we can rebuild them with the richer, augmented schema.
    """
    cur = conn.cursor()
    # Order matters because of foreign-key dependencies
    tables = [
        "stock_prices",
        "holders_registry",
        "holders_categories",
        "exchanges",
        "companies",
    ]
    for tbl in tables:
        cur.execute(f"DROP TABLE IF EXISTS {tbl}")
    conn.commit()


def build_schema(conn: sqlite3.Connection):
    """Create the augmented schema after wiping any legacy tables."""
    _drop_legacy_tables(conn)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Core entity tables
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE companies (
            id      INTEGER PRIMARY KEY,
            symbol  TEXT UNIQUE NOT NULL,
            name    TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE exchanges (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE stock_prices (
            id            INTEGER PRIMARY KEY,
            company_id    INTEGER NOT NULL,
            exchange_id   INTEGER NOT NULL,
            date          TEXT    NOT NULL,  -- YYYY-MM-DD
            closing_price REAL    NOT NULL,
            FOREIGN KEY(company_id)  REFERENCES companies(id),
            FOREIGN KEY(exchange_id) REFERENCES exchanges(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE holders_categories (
            id          INTEGER PRIMARY KEY,
            description TEXT UNIQUE NOT NULL  -- e.g. 'record', 'beneficial'
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE holders_registry (
            id            INTEGER PRIMARY KEY,
            company_id    INTEGER NOT NULL,
            category_id   INTEGER NOT NULL,
            date          TEXT    NOT NULL,
            holders_count INTEGER NOT NULL,
            FOREIGN KEY(company_id)  REFERENCES companies(id),
            FOREIGN KEY(category_id) REFERENCES holders_categories(id)
        )
        """
    )

    conn.commit()

###############################################################################
# Core data required for the task
###############################################################################

def insert_core_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Company: MKTX
    cur.execute(
        "INSERT INTO companies (symbol, name) VALUES (?, ?)",
        ("MKTX", "MarketAxess Holdings Inc.")
    )
    cur.execute("SELECT id FROM companies WHERE symbol = 'MKTX'")
    mktx_id = cur.fetchone()[0]

    # Exchanges
    cur.executemany(
        "INSERT INTO exchanges (name) VALUES (?)",
        [
            ("NASDAQ Global Select Market",),
            ("NYSE",),  # extra exchange for noise
        ]
    )
    cur.execute("SELECT id FROM exchanges WHERE name = ?", ("NASDAQ Global Select Market",))
    nasdaq_id = cur.fetchone()[0]

    # Holder categories
    cur.executemany(
        "INSERT INTO holders_categories (description) VALUES (?)",
        [
            ("record",),
            ("beneficial",),  # additional, not needed
        ]
    )
    cur.execute("SELECT id FROM holders_categories WHERE description = 'record'")
    record_cat_id = cur.fetchone()[0]

    # Ground-truth rows for the task
    cur.execute(
        "INSERT INTO stock_prices (company_id, exchange_id, date, closing_price) VALUES (?, ?, ?, ?)",
        (mktx_id, nasdaq_id, "2015-02-20", 78.97)
    )
    cur.execute(
        "INSERT INTO holders_registry (company_id, category_id, date, holders_count) VALUES (?, ?, ?, ?)",
        (mktx_id, record_cat_id, "2015-02-20", 28)
    )

    conn.commit()

###############################################################################
# Distractor / noise data
###############################################################################

def _date_range(start: datetime, days: int):
    for i in range(days):
        yield start + timedelta(days=i)


def insert_distractor_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    random.seed(123)

    # Extra companies
    extra_companies = [
        ("FAKE", "Fictitious Analytics & Knowledge Enterprises"),
        ("ACME", "ACME Explosives Co."),
        ("WXYZ", "WXYZ Holdings"),
    ]
    cur.executemany("INSERT INTO companies (symbol, name) VALUES (?, ?)", extra_companies)

    # Fetch ids for later use
    cur.execute("SELECT id, symbol FROM companies")
    company_map = {symbol: cid for cid, symbol in cur.fetchall()}

    # Additional exchanges
    more_exchanges = ["CBOE", "LSE", "TSX"]
    cur.executemany("INSERT INTO exchanges (name) VALUES (?)", [(n,) for n in more_exchanges])
    cur.execute("SELECT id, name FROM exchanges")
    exchange_map = {name: eid for eid, name in cur.fetchall()}

    # Holder categories map
    cur.execute("SELECT id, description FROM holders_categories")
    cat_map = {desc: cid for cid, desc in cur.fetchall()}

    # Generate synthetic price & holder data (irrelevant to the answer)
    start_date = datetime(2014, 1, 1)
    all_dates = [d.strftime("%Y-%m-%d") for d in _date_range(start_date, 60)]

    for symbol, cid in company_map.items():
        for date in all_dates:
            # Avoid duplicating the *truth* row
            if symbol == "MKTX" and date == "2015-02-20":
                continue
            for ex_id in exchange_map.values():
                price = round(random.uniform(20, 150), 2)
                cur.execute(
                    "INSERT INTO stock_prices (company_id, exchange_id, date, closing_price) VALUES (?, ?, ?, ?)",
                    (cid, ex_id, date, price)
                )

            # Holder counts
            for cat_id in cat_map.values():
                holders_cnt = random.randint(5, 500)
                cur.execute(
                    "INSERT INTO holders_registry (company_id, category_id, date, holders_count) VALUES (?, ?, ?, ?)",
                    (cid, cat_id, date, holders_cnt)
                )

    conn.commit()

###############################################################################
# Entry-point
###############################################################################

def main():  # noqa: D401
    """CLI wrapper: create the augmented DB at the provided path."""
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB (fixed)")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path of the SQLite DB to create / overwrite",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        build_schema(conn)
        insert_core_data(conn)
        insert_distractor_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
