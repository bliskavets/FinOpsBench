import argparse
import sqlite3
import os
import random
from datetime import datetime

"""
Synthetic Database Generator (augmented version)
------------------------------------------------
This generator purposefully creates a *richer* schema than the minimal one that
is required to compute the growth-rate in cash dividends received in 2010
compared to 2009.  The extra tables/rows are included to increase the search
space an autonomous agent must explore.

Schema (v2)
===========
1. companies
       id              INTEGER PRIMARY KEY AUTOINCREMENT
       name            TEXT UNIQUE NOT NULL
       sector          TEXT
       country         TEXT

2. dividend_reports   -- **the relevant information lives here**
       id              INTEGER PRIMARY KEY AUTOINCREMENT
       company_id      INTEGER  REFERENCES companies(id)
       fiscal_year     INTEGER  NOT NULL
       dividend_type   TEXT     -- e.g. "cash", "stock", "special"
       amount_million  REAL     -- expressed in USD millions

3. market_indices     -- completely IRRELEVANT for the answer
       id              INTEGER PRIMARY KEY AUTOINCREMENT
       name            TEXT
       year            INTEGER
       index_value     REAL

4. fx_rates           -- also irrelevant but plausible financial table
       id              INTEGER PRIMARY KEY AUTOINCREMENT
       year            INTEGER
       currency        TEXT
       rate_to_usd     REAL

5. financial_kpis     -- more noise
       id              INTEGER PRIMARY KEY AUTOINCREMENT
       company_id      INTEGER REFERENCES companies(id)
       year            INTEGER
       kpi_name        TEXT
       kpi_value       REAL

The *correct* answer relies ONLY on the dividend_reports rows for a single
company, but the presence of confounding rows/companies/types should make the
environment more challenging.
"""

# ---------------------------------------------------------------------------
# Helper functions – schema creation
# ---------------------------------------------------------------------------

def create_tables(conn: sqlite3.Connection):
    cursor = conn.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            name     TEXT UNIQUE NOT NULL,
            sector   TEXT,
            country  TEXT
        )
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS dividend_reports (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id      INTEGER NOT NULL,
            fiscal_year     INTEGER NOT NULL,
            dividend_type   TEXT NOT NULL,
            amount_million  REAL NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        )
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS market_indices (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT,
            year        INTEGER,
            index_value REAL
        )
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS fx_rates (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            year        INTEGER,
            currency    TEXT,
            rate_to_usd REAL
        )
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_kpis (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id  INTEGER,
            year        INTEGER,
            kpi_name    TEXT,
            kpi_value   REAL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        )
        """
    )

    conn.commit()

# ---------------------------------------------------------------------------
# Seeding helpers
# ---------------------------------------------------------------------------

def seed_companies(conn: sqlite3.Connection):
    companies = [
        ("Celanese Corporation", "Chemicals", "USA"),   # target company
        ("Acme Widgets Inc.", "Manufacturing", "USA"),
        ("Globex Corp.", "Conglomerate", "UK"),
        ("Soylent Industries", "Food", "CAN"),
    ]
    conn.executemany(
        "INSERT OR IGNORE INTO companies (name, sector, country) VALUES (?, ?, ?)",
        companies,
    )
    conn.commit()


def _company_id(conn: sqlite3.Connection, company_name: str) -> int:
    cur = conn.execute("SELECT id FROM companies WHERE name = ?", (company_name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Company '{company_name}' not found after seeding.")
    return int(row[0])


def seed_dividends(conn: sqlite3.Connection):
    # Seed relevant dividends for Celanese Corporation
    cel_id = _company_id(conn, "Celanese Corporation")
    cel_dividends = [
        (cel_id, 2009, "cash", 56.0),
        (cel_id, 2010, "cash", 71.0),
        (cel_id, 2011, "cash", 78.0),  # additional but irrelevant for question
        # Additional dividend types to confuse an agent
        (cel_id, 2010, "stock", 10.0),
        (cel_id, 2009, "special", 5.0),
    ]

    # Seed fake dividends for other companies over various years
    other_records = []
    for comp in ["Acme Widgets Inc.", "Globex Corp.", "Soylent Industries"]:
        cid = _company_id(conn, comp)
        for yr in range(2007, 2013):
            amount = random.uniform(10, 120)  # random noise
            dtype = random.choice(["cash", "stock", "special"])
            other_records.append((cid, yr, dtype, round(amount, 2)))

    all_records = cel_dividends + other_records
    conn.executemany(
        """
        INSERT INTO dividend_reports (company_id, fiscal_year, dividend_type, amount_million)
        VALUES (?, ?, ?, ?)
        """,
        all_records,
    )
    conn.commit()


def seed_market_indices(conn: sqlite3.Connection):
    indices = [
        ("S&P 500", yr, random.uniform(800, 4800)) for yr in range(2000, 2023)
    ]
    conn.executemany(
        "INSERT INTO market_indices (name, year, index_value) VALUES (?, ?, ?)",
        indices,
    )
    conn.commit()


def seed_fx_rates(conn: sqlite3.Connection):
    for yr in range(2000, 2023):
        # very rough synthetic FX rates
        conn.execute(
            "INSERT INTO fx_rates (year, currency, rate_to_usd) VALUES (?, ?, ?)",
            (yr, "EUR", round(random.uniform(0.8, 1.4), 4)),
        )
        conn.execute(
            "INSERT INTO fx_rates (year, currency, rate_to_usd) VALUES (?, ?, ?)",
            (yr, "JPY", round(random.uniform(100, 140), 2)),
        )
    conn.commit()


def seed_financial_kpis(conn: sqlite3.Connection):
    cur = conn.execute("SELECT id FROM companies")
    all_company_ids = [r[0] for r in cur.fetchall()]

    kpi_names = ["revenue", "ebitda", "net_income"]
    for cid in all_company_ids:
        for yr in range(2005, 2023):
            for kpi in kpi_names:
                value = round(random.uniform(100, 5000), 2)
                conn.execute(
                    "INSERT INTO financial_kpis (company_id, year, kpi_name, kpi_value) VALUES (?, ?, ?, ?)",
                    (cid, yr, kpi, value),
                )
    conn.commit()

# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def main(output_path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    # Delete existing file to start fresh (helps during iterative dev)
    if os.path.exists(output_path):
        os.remove(output_path)

    conn = sqlite3.connect(output_path)
    try:
        create_tables(conn)
        seed_companies(conn)
        seed_dividends(conn)
        seed_market_indices(conn)  # irrelevant noise
        seed_fx_rates(conn)        # irrelevant noise
        seed_financial_kpis(conn)  # irrelevant noise
    finally:
        conn.close()

    print(f"Synthetic augmented DB created at '{output_path}' ({datetime.now()})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite database should be generated",
    )
    args = parser.parse_args()

    main(args.output)
