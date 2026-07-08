import argparse
import os
import random
import sqlite3
from datetime import datetime, timedelta


#######################################################################
# Synthetic Finance DB – Augmented Version
#---------------------------------------------------------------
# Compared to the minimal database, this version
# 1. Splits data across multiple tables (companies, indices, prices, normalised_returns)
# 2. Adds a large amount of distracting / irrelevant data (extra companies, indices,
#    daily close prices, etc.)
# 3. Still contains the critical rows that allow the question to be answered via
#    the normalised_returns table for the company "Global Payments".
#######################################################################

SCHEMA_SQL = {
    "companies": """
        CREATE TABLE companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            ticker TEXT NOT NULL UNIQUE,
            sector TEXT
        );
    """,
    "indices": """
        CREATE TABLE indices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            category TEXT
        );
    """,
    "stock_prices": """
        CREATE TABLE stock_prices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            price_date TEXT NOT NULL,   -- YYYY-MM-DD
            close_price REAL NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
    """,
    "index_levels": """
        CREATE TABLE index_levels (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            index_id INTEGER NOT NULL,
            level_date TEXT NOT NULL,
            level REAL NOT NULL,
            FOREIGN KEY(index_id) REFERENCES indices(id)
        );
    """,
    "normalised_returns": """
        -- Holds $100-normalised cumulative return series, exactly the data that
        -- appears in the 10-K graph.  These values are what the tools will use
        -- to compute the investor’s dollar profit.
        CREATE TABLE normalised_returns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            ref_date TEXT NOT NULL,
            cumulative_value REAL NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
    """,
}

# --------------------------------------------------------------------------------------
# Helper functions
# --------------------------------------------------------------------------------------


def create_connection(db_path: str):
    if os.path.exists(db_path):
        os.remove(db_path)  # start clean for reproducibility
    return sqlite3.connect(db_path)


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    for ddl in SCHEMA_SQL.values():
        cur.execute(ddl)
    conn.commit()


# --------------------------------------------------------------------------------------
# Data generation helpers
# --------------------------------------------------------------------------------------

_RANDOM = random.Random(42)  # deterministic "random" numbers


COMPANY_NAMES = [
    "Global Payments",  # <- the one relevant to the question
    "Alpha Dynamics",
    "Bright Future Tech",
    "Celsius Motors",
    "Delta Logistics",
    "EverGreen Bio",
]

SECTORS = [
    "Information Technology",
    "Consumer Discretionary",
    "Industrials",
    "Health Care",
    "Energy",
]

INDEX_NAMES = [
    "S&P 500",
    "S&P Information Technology",
    "NASDAQ 100",
    "Dow Jones Industrial Average",
]


# The two dates that matter for the question
QUESTION_DATES = {
    "2012-05-31": 100.00,
    "2015-05-31": 246.72,
}


# --------------------------------------------------------------------------------------
# Population routines
# --------------------------------------------------------------------------------------

def populate_companies(cur: sqlite3.Cursor):
    companies = []
    for name in COMPANY_NAMES:
        ticker = "".join(w[0] for w in name.split()).upper()[:4]
        sector = _RANDOM.choice(SECTORS)
        companies.append((name, ticker, sector))
    cur.executemany(
        "INSERT INTO companies (name, ticker, sector) VALUES (?, ?, ?);",
        companies,
    )


def populate_indices(cur: sqlite3.Cursor):
    idx_rows = [(name, "Market Index") for name in INDEX_NAMES]
    cur.executemany(
        "INSERT INTO indices (name, category) VALUES (?, ?);",
        idx_rows,
    )


def _random_walk(start_price: float, days: int):
    price = start_price
    for _ in range(days):
        # daily pct change between -2% and +2%
        pct = _RANDOM.uniform(-0.02, 0.02)
        price *= (1 + pct)
        yield round(price, 2)


def populate_stock_prices(cur: sqlite3.Cursor):
    # Fetch company IDs
    cur.execute("SELECT id, name FROM companies;")
    company_rows = cur.fetchall()

    start_date = datetime(2012, 1, 1)
    n_days = 6 * 365  # roughly six years of daily prices

    for comp_id, comp_name in company_rows:
        base_price = _RANDOM.uniform(10, 200)
        date_iter = (start_date + timedelta(days=i) for i in range(n_days))
        for dt, close in zip(date_iter, _random_walk(base_price, n_days)):
            cur.execute(
                "INSERT INTO stock_prices (company_id, price_date, close_price) VALUES (?, ?, ?);",
                (comp_id, dt.strftime("%Y-%m-%d"), close),
            )


def populate_index_levels(cur: sqlite3.Cursor):
    cur.execute("SELECT id FROM indices;")
    idx_ids = [row[0] for row in cur.fetchall()]

    start_date = datetime(2012, 1, 1)
    n_days = 6 * 365

    for idx_id in idx_ids:
        base_level = _RANDOM.uniform(1000, 5000)
        date_iter = (start_date + timedelta(days=i) for i in range(n_days))
        for dt, level in zip(date_iter, _random_walk(base_level, n_days)):
            cur.execute(
                "INSERT INTO index_levels (index_id, level_date, level) VALUES (?, ?, ?);",
                (idx_id, dt.strftime("%Y-%m-%d"), level),
            )


def populate_normalised_returns(cur: sqlite3.Cursor):
    # First, insert rows for *all* companies with fabricated values.
    cur.execute("SELECT id, name FROM companies;")
    for comp_id, comp_name in cur.fetchall():
        # For each fiscal year-end (May 31) between 2012-2017, fabricate cumulative values
        for year in range(2012, 2018):
            ref_date = f"{year}-05-31"
            if comp_name == "Global Payments" and ref_date in QUESTION_DATES:
                # Use the TRUE values necessary for the answer
                cumulative_val = QUESTION_DATES[ref_date]
            else:
                # Generate plausible but irrelevant numbers
                base = 100.0
                growth = (year - 2012) * _RANDOM.uniform(0.05, 0.50)
                cumulative_val = round(base * (1 + growth), 2)
            cur.execute(
                "INSERT INTO normalised_returns (company_id, ref_date, cumulative_value) VALUES (?, ?, ?);",
                (comp_id, ref_date, cumulative_val),
            )


# --------------------------------------------------------------------------------------
# MAIN ENTRY
# --------------------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path to the SQLite DB file to be created.",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)

    try:
        create_schema(conn)
        cur = conn.cursor()

        # Populate all tables
        populate_companies(cur)
        populate_indices(cur)
        populate_stock_prices(cur)
        populate_index_levels(cur)
        populate_normalised_returns(cur)

        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    main()
