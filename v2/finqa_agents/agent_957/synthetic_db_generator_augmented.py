import argparse
import sqlite3
import os
import random
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script creates a richer, noisier SQLite database than the minimal one used in the
basic environment.  The goal is to lengthen the reasoning path and sprinkle in many
irrelevant facts so that an agent has to follow the correct chain of IDs / look-ups to
recover Entergy New Orleans' 2003 Net Income and Net Revenue.

Schema
======
• companies
    id          INTEGER PRIMARY KEY
    name        TEXT UNIQUE NOT NULL
    ticker      TEXT UNIQUE
    sector      TEXT

• fiscal_years
    id          INTEGER PRIMARY KEY
    company_id  INTEGER NOT NULL  — FK → companies(id)
    year        INTEGER NOT NULL
    currency    TEXT              — e.g. "USD"
    UNIQUE(company_id, year)

• income_statement_items
    id              INTEGER PRIMARY KEY
    fiscal_year_id  INTEGER NOT NULL  — FK → fiscal_years(id)
    metric          TEXT NOT NULL     — e.g. "Net Income", "Net Revenue"
    amount_millions REAL NOT NULL
    UNIQUE(fiscal_year_id, metric)

The generator inserts realistic—but wholly synthetic—data for several companies and
multiple fiscal years so that tools need to do multi-step joins.
"""

def create_schema(conn: sqlite3.Connection):
    c = conn.cursor()

    c.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            ticker TEXT UNIQUE,
            sector TEXT
        )
        """
    )

    c.execute(
        """
        CREATE TABLE IF NOT EXISTS fiscal_years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            currency TEXT DEFAULT 'USD',
            UNIQUE(company_id, year),
            FOREIGN KEY(company_id) REFERENCES companies(id)
        )
        """
    )

    c.execute(
        """
        CREATE TABLE IF NOT EXISTS income_statement_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year_id INTEGER NOT NULL,
            metric TEXT NOT NULL,
            amount_millions REAL NOT NULL,
            UNIQUE(fiscal_year_id, metric),
            FOREIGN KEY(fiscal_year_id) REFERENCES fiscal_years(id)
        )
        """
    )

    conn.commit()


def insert_company(conn: sqlite3.Connection, name: str, ticker: str, sector: str) -> int:
    c = conn.cursor()
    c.execute(
        "INSERT OR IGNORE INTO companies(name, ticker, sector) VALUES (?,?,?)",
        (name, ticker, sector),
    )
    conn.commit()
    # Return company_id
    c.execute("SELECT id FROM companies WHERE name = ?", (name,))
    return c.fetchone()[0]


def insert_fiscal_year(conn: sqlite3.Connection, company_id: int, year: int) -> int:
    c = conn.cursor()
    c.execute(
        "INSERT OR IGNORE INTO fiscal_years(company_id, year) VALUES (?,?)",
        (company_id, year),
    )
    conn.commit()
    c.execute(
        "SELECT id FROM fiscal_years WHERE company_id = ? AND year = ?", (company_id, year)
    )
    return c.fetchone()[0]


def insert_metric(conn: sqlite3.Connection, fy_id: int, metric: str, amount: float):
    c = conn.cursor()
    c.execute(
        "INSERT OR REPLACE INTO income_statement_items(fiscal_year_id, metric, amount_millions) VALUES (?,?,?)",
        (fy_id, metric, amount),
    )
    conn.commit()


def populate_target_company(conn: sqlite3.Connection):
    """Insert Entergy New Orleans data including the crucial 2003 numbers."""
    entergy_id = insert_company(conn, "Entergy New Orleans", "ENO", "Utilities")

    # Insert several years with synthetic figures
    data = {
        2002: {"Net Income": -3.0, "Net Revenue": 195.0},
        2003: {"Net Income": 7.9, "Net Revenue": 208.3},  # <-- critical year
        2004: {"Net Income": 28.1, "Net Revenue": 239.0},
        2005: {"Net Income": 26.4, "Net Revenue": 255.7},
    }
    for year, metrics in data.items():
        fy_id = insert_fiscal_year(conn, entergy_id, year)
        for metric, amount in metrics.items():
            insert_metric(conn, fy_id, metric, amount)


def populate_decoy_companies(conn: sqlite3.Connection, num_companies: int = 5):
    sectors = ["Technology", "Healthcare", "Finance", "Energy", "Retail"]
    metrics = ["Net Income", "Net Revenue", "Operating Cash Flow", "EBITDA"]

    for idx in range(num_companies):
        name = f"FakeCorp {idx+1}"
        ticker = f"F{idx+1:03d}"
        sector = random.choice(sectors)
        company_id = insert_company(conn, name, ticker, sector)

        for year in range(2001, 2006):
            fy_id = insert_fiscal_year(conn, company_id, year)
            for metric in metrics:
                # Produce some random but plausible numbers
                base = random.uniform(50, 500)
                noise = random.uniform(-20, 20)
                amount = round(base + noise, 1)
                insert_metric(conn, fy_id, metric, amount)


def create_augmented_database(db_path: str):
    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    # Remove file if it already exists to start clean (idempotent behavior)
    if os.path.exists(db_path):
        os.remove(db_path)

    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        populate_target_company(conn)
        populate_decoy_companies(conn, num_companies=8)  # lots of noise


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB with additional complexity.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
    print(f"Augmented synthetic finance DB created at: {args.output}")


if __name__ == "__main__":
    main()
