import argparse
import os
import sqlite3
import random
from typing import List, Tuple

"""Synthetic Finance Database (Augmented Version)
-------------------------------------------------
This script builds a *richer* SQLite database than the minimal version created
in `synthetic_db_generator.py`.  The goal is to introduce additional tables,
relationships and data that make the retrieval path to the final answer less
obvious while **preserving** the ability to obtain the required information
(i.e., the S&P 500 index closing values for 2011 and 2016).

Schema (high–level):

1. index_meta
   - index_id      INTEGER PK
   - index_name    TEXT UNIQUE
   - base_year     INTEGER
   - description   TEXT

2. index_annual_returns
   - id            INTEGER PK
   - index_id      INTEGER   (FK -> index_meta.index_id)
   - year          INTEGER
   - closing_value REAL      -- value rebased to 100 in base year
   - dividend_yield REAL     -- NOT needed for the task (noise)
   - total_return  REAL      -- NOT needed for the task (noise)

3. index_monthly_values  (decoy table)
   - id            INTEGER PK
   - index_id      INTEGER
   - year          INTEGER
   - month         INTEGER 1-12
   - value         REAL

4. company_financials  (completely unrelated to the task)
   - company_id    INTEGER PK
   - company_name  TEXT
   - fiscal_year   INTEGER
   - revenue       REAL
   - net_income    REAL

The **answer-critical** data lives in `index_meta` and
`index_annual_returns`.  The rest is added to increase the search
surface.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _exec(cur: sqlite3.Cursor, stmt: str, params: Tuple = ()):  # small wrapper
    cur.execute(stmt, params)


def _create_tables(cur: sqlite3.Cursor):
    # 1) Meta table for all indices we will track
    _exec(
        cur,
        """
        CREATE TABLE index_meta (
            index_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            index_name   TEXT UNIQUE NOT NULL,
            base_year    INTEGER NOT NULL,
            description  TEXT
        );
        """,
    )

    # 2) Annual summary values
    _exec(
        cur,
        """
        CREATE TABLE index_annual_returns (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            index_id      INTEGER NOT NULL,
            year          INTEGER NOT NULL,
            closing_value REAL NOT NULL,
            dividend_yield REAL,
            total_return   REAL,
            FOREIGN KEY(index_id) REFERENCES index_meta(index_id)
        );
        """,
    )

    # 3) Monthly values (not necessary for the answer – decoy)
    _exec(
        cur,
        """
        CREATE TABLE index_monthly_values (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            index_id  INTEGER NOT NULL,
            year      INTEGER NOT NULL,
            month     INTEGER NOT NULL,
            value     REAL NOT NULL,
            FOREIGN KEY(index_id) REFERENCES index_meta(index_id)
        );
        """,
    )

    # 4) Irrelevant company-level financials (additional noise)
    _exec(
        cur,
        """
        CREATE TABLE company_financials (
            company_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT NOT NULL,
            fiscal_year  INTEGER NOT NULL,
            revenue      REAL,
            net_income   REAL
        );
        """,
    )


def _populate_index_meta(cur: sqlite3.Cursor) -> dict:
    """Insert several indices and return mapping name -> id."""
    indices: List[Tuple[str, int, str]] = [
        ("S&P 500", 2011, "Standard & Poor's 500 Composite Stock Index"),
        ("Loews Common Stock", 2011, "Loews rebased total return series"),
        ("Dow Jones Industrial Average", 2011, "DJIA price return index"),
        ("NASDAQ Composite", 2011, "Nasdaq composite price index"),
        ("FTSE 100", 2011, "U.K. FTSE 100 index"),
    ]
    for name, base_year, desc in indices:
        _exec(
            cur,
            "INSERT INTO index_meta (index_name, base_year, description) VALUES (?,?,?);",
            (name, base_year, desc),
        )
    # Retrieve ids
    cur.execute("SELECT index_id, index_name FROM index_meta;")
    return {row[1]: row[0] for row in cur.fetchall()}


def _populate_index_annual_returns(cur: sqlite3.Cursor, id_map: dict):
    """Insert annual closing values for all indices (2010-2020).
    For the S&P 500 we use the exact data from the scenario rebased to 100 in
    2011 so the final answer is reproducible.  Other series are fabricated.
    """
    # --- Data for S&P 500 (exact) -------------------------------------------------
    sp500_values = {
        2011: 100.00,
        2012: 116.00,
        2013: 153.57,
        2014: 174.60,
        2015: 177.01,
        2016: 198.18,
    }
    idx_id = id_map["S&P 500"]
    for yr, val in sp500_values.items():
        # Add some plausible but irrelevant fields (dividend_yield, total_return)
        dividend = round(random.uniform(1.5, 2.5), 2)
        total_return = round(((val / sp500_values[2011]) - 1) * 100, 2)
        _exec(
            cur,
            """
            INSERT INTO index_annual_returns
                (index_id, year, closing_value, dividend_yield, total_return)
            VALUES (?,?,?,?,?);
            """,
            (idx_id, yr, val, dividend, total_return),
        )

    # --- Fabricated data for other indices ---------------------------------------
    def random_values(base: float) -> dict:
        current = base
        d = {}
        for year in range(2011, 2017):
            growth = random.uniform(-0.1, 0.25)  # -10% to +25% each year
            current = round(current * (1 + growth), 2)
            d[year] = current
        return d

    for name in ("Loews Common Stock", "Dow Jones Industrial Average", "NASDAQ Composite", "FTSE 100"):
        idx_id_other = id_map[name]
        vals = random_values(100.0)
        for yr, val in vals.items():
            _exec(
                cur,
                "INSERT INTO index_annual_returns (index_id, year, closing_value) VALUES (?,?,?);",
                (idx_id_other, yr, val),
            )


def _populate_monthly_values(cur: sqlite3.Cursor, id_map: dict):
    """Create decoy monthly values for all indices (noise only)."""
    for idx_name, idx_id in id_map.items():
        for yr in range(2011, 2017):
            base = random.uniform(80, 120)
            for month in range(1, 13):
                # Add some random drift
                base *= random.uniform(0.97, 1.03)
                value = round(base, 2)
                _exec(
                    cur,
                    "INSERT INTO index_monthly_values (index_id, year, month, value) VALUES (?,?,?,?);",
                    (idx_id, yr, month, value),
                )


def _populate_company_financials(cur: sqlite3.Cursor):
    companies = [
        "Loews Corporation",
        "Chubb Limited",
        "Energy Transfer LP",
        "Transocean Ltd.",
        "Noble Corporation",
    ]
    for comp in companies:
        for year in range(2011, 2017):
            revenue = round(random.uniform(2, 40), 2) * 1e3  # fake numbers in millions
            net_income = revenue * random.uniform(-0.1, 0.2)
            _exec(
                cur,
                "INSERT INTO company_financials (company_name, fiscal_year, revenue, net_income) VALUES (?,?,?,?);",
                (comp, year, revenue, round(net_income, 2)),
            )


def create_augmented_database(path: str):
    # Remove existing file so the generator is idempotent
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # 1) Create all tables
    _create_tables(cur)

    # 2) Populate with data
    index_id_mapping = _populate_index_meta(cur)
    _populate_index_annual_returns(cur, index_id_mapping)
    _populate_monthly_values(cur, index_id_mapping)
    _populate_company_financials(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Command-line Entrypoint
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database for the agent environment.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
