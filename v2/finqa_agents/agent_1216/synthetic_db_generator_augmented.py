import argparse
import os
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
Builds a *richer* synthetic SQLite database meant to resemble a realistic
multi-company, multi-year tax-reconciliation dataset.  
The goal is to preserve the core information required to answer the task
(the 2007 opening and closing balances of *Celanese*’s unrecognized tax
benefits) while adding distracting records and a more relational schema so
that solving the task requires navigating several hops.

Schema overview
===============
1. company                       – master list of legal entities.
2. fiscal_year                   – distinct fiscal years (1999-2025 for noise).
3. tax_reconciliation_header     – one header per (company, year, category).
4. tax_reconciliation_line       – individual line items linked to a header.
5. currency_rate                 – FX rates to USD (irrelevant to the answer).

Only tables 1-4 are needed for the answer, but *currency_rate* is included to
increase the chance of an agent choosing the wrong path.
"""

def exec_script(conn: sqlite3.Connection, script: str) -> None:
    """Execute a multiline SQL script."""
    conn.executescript(script)


def build_schema(conn: sqlite3.Connection) -> None:
    schema_sql = """
    PRAGMA foreign_keys = ON;

    DROP TABLE IF EXISTS currency_rate;
    DROP TABLE IF EXISTS tax_reconciliation_line;
    DROP TABLE IF EXISTS tax_reconciliation_header;
    DROP TABLE IF EXISTS fiscal_year;
    DROP TABLE IF EXISTS company;

    CREATE TABLE company (
        id      INTEGER PRIMARY KEY AUTOINCREMENT,
        name    TEXT NOT NULL UNIQUE
    );

    CREATE TABLE fiscal_year (
        id      INTEGER PRIMARY KEY AUTOINCREMENT,
        year    INTEGER NOT NULL UNIQUE
    );

    CREATE TABLE tax_reconciliation_header (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        company_id    INTEGER NOT NULL REFERENCES company(id),
        fiscal_year_id INTEGER NOT NULL REFERENCES fiscal_year(id),
        category      TEXT NOT NULL,       -- e.g. "unrecognized_tax_benefits"
        currency      TEXT NOT NULL DEFAULT 'USD'
    );

    CREATE TABLE tax_reconciliation_line (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        header_id  INTEGER NOT NULL REFERENCES tax_reconciliation_header(id),
        label      TEXT NOT NULL,
        amount     REAL NOT NULL
    );

    CREATE TABLE currency_rate (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        currency    TEXT NOT NULL,
        fiscal_year INTEGER NOT NULL,
        rate_to_usd REAL NOT NULL
    );
    """
    exec_script(conn, schema_sql)


def seed_reference_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # 1. Companies
    companies = ["Celanese", "OtherCorp", "Fictional Industries"]
    cur.executemany("INSERT INTO company(name) VALUES (?);", [(c,) for c in companies])

    # 2. Fiscal years (1999-2025)
    years = [(y,) for y in range(1999, 2026)]
    cur.executemany("INSERT INTO fiscal_year(year) VALUES (?);", years)

    # 3. Currency rates (noise only)
    currency_rates: List[Tuple[str, int, float]] = []
    for y in range(1999, 2026):
        currency_rates.extend([
            ("EUR", y, 1.1 + ((y % 5) * 0.02)),
            ("CAD", y, 0.75 + ((y % 3) * 0.01)),
            ("MXN", y, 0.05 + ((y % 4) * 0.005)),
        ])
    cur.executemany(
        "INSERT INTO currency_rate(currency, fiscal_year, rate_to_usd) VALUES (?, ?, ?);",
        currency_rates,
    )

    conn.commit()


def _get_company_id(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.cursor()
    cur.execute("SELECT id FROM company WHERE name = ?;", (name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Company '{name}' not found in DB.")
    return row[0]


def _get_year_id(conn: sqlite3.Connection, year: int) -> int:
    cur = conn.cursor()
    cur.execute("SELECT id FROM fiscal_year WHERE year = ?;", (year,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Fiscal year '{year}' missing in DB.")
    return row[0]


def insert_reconciliation(
    conn: sqlite3.Connection,
    company: str,
    year: int,
    category: str,
    lines: List[Tuple[str, float]],
) -> None:
    """Helper to insert a full reconciliation (header + multiple lines)."""
    comp_id = _get_company_id(conn, company)
    year_id = _get_year_id(conn, year)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO tax_reconciliation_header(company_id, fiscal_year_id, category) VALUES (?,?,?);",
        (comp_id, year_id, category),
    )
    header_id = cur.lastrowid

    cur.executemany(
        "INSERT INTO tax_reconciliation_line(header_id, label, amount) VALUES (?,?,?);",
        [(header_id, lbl, amt) for lbl, amt in lines],
    )
    conn.commit()


def seed_financial_data(conn: sqlite3.Connection) -> None:
    """Insert both the *relevant* Celanese 2007 data and plenty of distractors."""
    # --- Relevant reconciliation for Celanese 2007 --------------------------
    celanese_2007_lines = [
        ("balance as of january 1", 193.0),
        ("increases in tax positions for the current year", 2.0),
        ("increases in tax positions for prior years", 28.0),
        ("decreases in tax positions of prior years", -21.0),
        ("settlements", -2.0),
        ("balance as of december 31", 200.0),
    ]
    insert_reconciliation(
        conn,
        company="Celanese",
        year=2007,
        category="unrecognized_tax_benefits",
        lines=celanese_2007_lines,
    )

    # --- Add surrounding years for Celanese (noise) -------------------------
    celanese_2006_lines = [
        ("balance as of january 1", 170.0),
        ("balance as of december 31", 193.0),
    ]
    insert_reconciliation(conn, "Celanese", 2006, "unrecognized_tax_benefits", celanese_2006_lines)

    celanese_2008_lines = [
        ("balance as of january 1", 200.0),
        ("balance as of december 31", 215.0),
    ]
    insert_reconciliation(conn, "Celanese", 2008, "unrecognized_tax_benefits", celanese_2008_lines)

    # --- Insert similar data for other companies (distractors) --------------
    othercorp_2007_lines = [
        ("balance as of january 1", 50.0),
        ("balance as of december 31", 65.0),
    ]
    insert_reconciliation(conn, "OtherCorp", 2007, "unrecognized_tax_benefits", othercorp_2007_lines)

    fiction_2007_lines = [
        ("balance as of january 1", 500.0),
        ("balance as of december 31", 450.0),  # negative change
    ]
    insert_reconciliation(conn, "Fictional Industries", 2007, "deferred_tax_assets", fiction_2007_lines)


def build_database(output_path: str) -> None:
    if os.path.exists(output_path):
        os.remove(output_path)
    conn = sqlite3.connect(output_path)
    try:
        build_schema(conn)
        seed_reference_data(conn)
        seed_financial_data(conn)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database (complex version)."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)
