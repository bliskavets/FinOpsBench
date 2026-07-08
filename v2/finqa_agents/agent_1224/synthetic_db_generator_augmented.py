import argparse
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* generator builds a richer SQLite database than the minimal
version created in `synthetic_db_generator.py`.  The added complexity is
intended to increase the reasoning depth required of an agent while keeping the
core information (quarterly cash dividends for Delphi Automotive PLC) intact
and discoverable.

Schema (v2)
===========
Table: companies
    company_id   INTEGER  PRIMARY KEY AUTOINCREMENT
    name         TEXT     UNIQUE NOT NULL

Table: dividends
    id                         INTEGER  PRIMARY KEY AUTOINCREMENT
    company_id                 INTEGER  REFERENCES companies(company_id)
    fiscal_year                INTEGER  NOT NULL
    fiscal_quarter             INTEGER  CHECK(fiscal_quarter BETWEEN 1 AND 4)
    dividend_per_share_usd     REAL     NOT NULL
    UNIQUE(company_id, fiscal_year, fiscal_quarter)

Table: stock_prices   -- **irrelevant noise**
    id            INTEGER PRIMARY KEY AUTOINCREMENT
    company_id    INTEGER  REFERENCES companies(company_id)
    trade_date    TEXT     NOT NULL  -- ISO date string YYYY-MM-DD
    close_price   REAL     NOT NULL

Only the *dividends* table is required to answer the target question, but the
presence of `companies` and an irrelevant but realistic `stock_prices` table
adds misleading breadcrumbs for the agent.
"""

_RANDOM_SEED = 42  # Keep the DB generation deterministic
random.seed(_RANDOM_SEED)

# ---------------------------------------------------------------------------
# Helpers to create and populate the DB
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.executescript(
        """
        DROP TABLE IF EXISTS stock_prices;
        DROP TABLE IF EXISTS dividends;
        DROP TABLE IF EXISTS companies;

        CREATE TABLE companies (
            company_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT UNIQUE NOT NULL
        );

        CREATE TABLE dividends (
            id                         INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id                 INTEGER NOT NULL,
            fiscal_year                INTEGER NOT NULL,
            fiscal_quarter             INTEGER NOT NULL CHECK(fiscal_quarter BETWEEN 1 AND 4),
            dividend_per_share_usd     REAL NOT NULL,
            UNIQUE(company_id, fiscal_year, fiscal_quarter),
            FOREIGN KEY(company_id) REFERENCES companies(company_id)
        );

        CREATE TABLE stock_prices (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id    INTEGER NOT NULL,
            trade_date    TEXT NOT NULL,
            close_price   REAL NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(company_id)
        );
        """
    )
    conn.commit()


def _insert_companies(conn: sqlite3.Connection) -> dict[str, int]:
    """Insert three companies and return a mapping name -> company_id."""
    companies = [
        "Delphi Automotive PLC",  # <-- company of interest
        "ACME Motors",            # noise company
        "Global Parts Inc."       # another noise company
    ]
    cur = conn.cursor()
    cur.executemany("INSERT INTO companies (name) VALUES (?)", [(c,) for c in companies])
    conn.commit()

    cur.execute("SELECT company_id, name FROM companies")
    return {name: cid for cid, name in cur.fetchall()}


def _insert_dividends(conn: sqlite3.Connection, company_map: dict[str, int]):
    """Populate quarterly dividends for each company across several years."""
    # --- Delphi Automotive PLC (signal) ------------------------------------
    delphi_id = company_map["Delphi Automotive PLC"]
    dividend_rows = []
    for year in range(2013, 2018):  # 2013–2017 inclusive
        for q in range(1, 5):
            if year == 2015:
                amount = 0.25  # per the scenario
            elif year == 2016:
                amount = 0.29  # per the scenario
            else:
                # plausible but irrelevant historical figures
                amount = round(random.uniform(0.15, 0.40), 2)
            dividend_rows.append((delphi_id, year, q, amount))

    # --- Noise companies ----------------------------------------------------
    for noise_name in ("ACME Motors", "Global Parts Inc."):
        cid = company_map[noise_name]
        for year in range(2013, 2018):
            for q in range(1, 5):
                amount = round(random.uniform(0.05, 0.60), 2)
                dividend_rows.append((cid, year, q, amount))

    conn.executemany(
        """
        INSERT INTO dividends (company_id, fiscal_year, fiscal_quarter, dividend_per_share_usd)
        VALUES (?, ?, ?, ?)
        """,
        dividend_rows,
    )
    conn.commit()


def _insert_stock_prices(conn: sqlite3.Connection, company_map: dict[str, int]):
    """Insert daily closing prices for one random year (noise only)."""
    start = date(2016, 1, 1)
    for cid in company_map.values():
        current = start
        price = random.uniform(10, 60)
        for _ in range(366):  # full leap year worth of prices → plenty of rows
            # small random walk
            price += random.uniform(-1, 1)
            price = max(price, 1.0)
            conn.execute(
                "INSERT INTO stock_prices (company_id, trade_date, close_price) VALUES (?, ?, ?)",
                (cid, current.isoformat(), round(price, 2)),
            )
            current += timedelta(days=1)
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Orchestrate population of all tables."""
    company_map = _insert_companies(conn)
    _insert_dividends(conn, company_map)
    _insert_stock_prices(conn, company_map)  # purely distractive


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
