import argparse
import os
import random
import sqlite3
from typing import List, Tuple

"""
Synthetic Database Generator – AUGMENTED VERSION (FIXED)
-------------------------------------------------------
Creates a richer SQLite database for the financial scenario.  In contrast to
`synthetic_db_generator.py`, the augmented DB introduces:

1. Multiple companies (decoys included).
2. Separate tables for fiscal periods (annual & quarterly).
3. Income-statement line items stored at a **granular** level (e.g. product
   revenue, service revenue) so that the *total* revenue for a year must be
   reconstructed by downstream logic / tools.
4. Extra, irrelevant rows (noise) intended to mislead immature agents.

The correct answer (45.3 % revenue growth for Illumina, Inc. from 2005→2006)
remains derivable – but only when the two annual segment-revenues are fetched
and summed before computing the growth percentage.

The previous version failed because SQLite does **not** allow expressions (e.g.
`COALESCE(quarter,0)`) inside `UNIQUE` or `PRIMARY KEY` clauses.  The fix below
stores `quarter` as a *non-nullable* integer with `DEFAULT 0`; annual rows use
`quarter = 0`, quarterly rows use 1-4.  This allows a plain-column UNIQUE
constraint.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper data
# ---------------------------------------------------------------------------
COMPANIES: List[str] = [
    "Illumina, Inc.",  # <- company relevant to the question
    "GenomicsCo PLC",
    "BioLabs LLC",
    "GeneTech Systems",
]

# Segment-level revenue (in thousands USD) for Illumina, *annual* periods only.
# The sum of the two segments equals the numbers used in the original minimal
# environment (50 583 for 2005 and 73 501 for 2006).
ILLUMINA_SEGMENT_REVENUE: List[Tuple[int, int, int]] = [
    # (fiscal_year, revenue_product, revenue_service)
    (2005, 35102, 15481),
    (2006, 48901, 24600),
]

# Add a sprinkling of quarterly data for Illumina (noise).
ILLUMINA_QUARTERS: List[Tuple[int, int, int, int]] = [
    # (fiscal_year, quarter, revenue_product, revenue_service)
    (2005, 1, 7600,  3800),
    (2005, 2, 8200,  3900),
    (2005, 3, 9350,  3800),
    (2005, 4, 9052,  3981),
    (2006, 1, 10300, 5400),
    (2006, 2, 11900, 5900),
    (2006, 3, 12950, 6400),
    (2006, 4, 13751, 6900),
]

# For the three *other* companies we generate random (and noisy) data between
# 2004-2007 to make the DB look realistic.
RANDOM_YEARS = range(2004, 2008)

# ---------------------------------------------------------------------------
# Schema helpers (FIXED UNIQUE constraint)
# ---------------------------------------------------------------------------
SCHEMA_SQL = {
    "companies": """
        CREATE TABLE IF NOT EXISTS companies (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL
        );
    """,

    # Each fiscal period is either an entire year or a quarter; annual rows use
    # quarter = 0 so we can create a simple UNIQUE constraint without SQL exprs.
    "fiscal_periods": """
        CREATE TABLE IF NOT EXISTS fiscal_periods (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id    INTEGER NOT NULL,
            fiscal_year   INTEGER NOT NULL,
            period_type   TEXT NOT NULL,         -- 'Annual' or 'Quarterly'
            quarter       INTEGER NOT NULL DEFAULT 0, -- 0 for annual, 1-4 for quarters
            currency      TEXT DEFAULT 'USD',
            UNIQUE(company_id, fiscal_year, period_type, quarter),
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
    """,

    "income_statement_items": """
        CREATE TABLE IF NOT EXISTS income_statement_items (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id        INTEGER NOT NULL,
            line_item        TEXT NOT NULL,      -- e.g. 'RevenueProduct'
            value            REAL NOT NULL,      -- thousands USD
            FOREIGN KEY(period_id) REFERENCES fiscal_periods(id)
        );
    """,

    # Legacy table retained for backward compatibility (not exposed to tools).
    "legacy_income_statements": """
        CREATE TABLE IF NOT EXISTS income_statements (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id   INTEGER NOT NULL,
            fiscal_year  INTEGER NOT NULL,
            revenue      INTEGER,
            net_loss     INTEGER,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
    """,
}


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    for sql in SCHEMA_SQL.values():
        cur.execute(sql)
    conn.commit()


# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

def insert_company(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("INSERT OR IGNORE INTO companies(name) VALUES (?);", (name,))
    cur.execute("SELECT id FROM companies WHERE name = ?;", (name,))
    return cur.fetchone()[0]


def insert_fiscal_period(cur: sqlite3.Cursor, company_id: int, fiscal_year: int, period_type: str, quarter: int = None):
    """Insert a fiscal period row and return its `id`.

    For annual periods `quarter` should be passed as `None` (internally stored
    as 0).  For quarterly periods use 1-4.
    """
    quarter_val = 0 if quarter is None else quarter
    cur.execute(
        """
        INSERT OR IGNORE INTO fiscal_periods(company_id, fiscal_year, period_type, quarter)
        VALUES (?,?,?,?);
        """,
        (company_id, fiscal_year, period_type, quarter_val),
    )
    cur.execute(
        """
        SELECT id FROM fiscal_periods
        WHERE company_id=? AND fiscal_year=? AND period_type=? AND quarter=?
        """,
        (company_id, fiscal_year, period_type, quarter_val),
    )
    return cur.fetchone()[0]


def insert_line_item(cur: sqlite3.Cursor, period_id: int, line_item: str, value: float):
    cur.execute(
        """
        INSERT INTO income_statement_items(period_id, line_item, value)
        VALUES (?,?,?);
        """,
        (period_id, line_item, value),
    )


# ---------------------------------------------------------------------------
# Populate Illumina (ground truth)
# ---------------------------------------------------------------------------

def populate_illumina(cur: sqlite3.Cursor):
    company_id = insert_company(cur, "Illumina, Inc.")

    # Annual data (segments only – total must be reconstructed).
    for year, rev_prod, rev_serv in ILLUMINA_SEGMENT_REVENUE:
        period_id = insert_fiscal_period(cur, company_id, year, "Annual")  # quarter defaults to 0
        insert_line_item(cur, period_id, "RevenueProduct", rev_prod)
        insert_line_item(cur, period_id, "RevenueService", rev_serv)
        # Additional irrelevant line items for realism.
        insert_line_item(cur, period_id, "COGS", round((rev_prod + rev_serv) * 0.45))
        insert_line_item(cur, period_id, "OperatingExpenses", round((rev_prod + rev_serv) * 0.30))

    # Quarterly noise.
    for year, quarter, rev_prod, rev_serv in ILLUMINA_QUARTERS:
        period_id = insert_fiscal_period(cur, company_id, year, "Quarterly", quarter)
        insert_line_item(cur, period_id, "RevenueProduct", rev_prod)
        insert_line_item(cur, period_id, "RevenueService", rev_serv)

    # Legacy summary table (single-row per year) – retained for backward compat.
    for year, rev_prod, rev_serv in ILLUMINA_SEGMENT_REVENUE:
        cur.execute(
            """
            INSERT OR REPLACE INTO income_statements(company_id, fiscal_year, revenue, net_loss)
            VALUES (?,?,?,?);
            """,
            (company_id, year, rev_prod + rev_serv, None),
        )


# ---------------------------------------------------------------------------
# Populate random (decoy) companies
# ---------------------------------------------------------------------------

def populate_random_company(cur: sqlite3.Cursor, name: str):
    company_id = insert_company(cur, name)

    for year in RANDOM_YEARS:
        # Annual period
        period_id = insert_fiscal_period(cur, company_id, year, "Annual")
        product = random.randint(20000, 80000)
        service = random.randint(10000, 40000)
        insert_line_item(cur, period_id, "RevenueProduct", product)
        insert_line_item(cur, period_id, "RevenueService", service)
        insert_line_item(cur, period_id, "COGS", round((product + service) * random.uniform(0.4, 0.6)))
        insert_line_item(cur, period_id, "OperatingExpenses", round((product + service) * random.uniform(0.25, 0.35)))

        # Quarterly noise
        for q in range(1, 5):
            q_period_id = insert_fiscal_period(cur, company_id, year, "Quarterly", q)
            q_prod = round(product / 4 * random.uniform(0.9, 1.1))
            q_serv = round(service / 4 * random.uniform(0.9, 1.1))
            insert_line_item(cur, q_period_id, "RevenueProduct", q_prod)
            insert_line_item(cur, q_period_id, "RevenueService", q_serv)

        # Legacy summary table for confusion.
        cur.execute(
            """
            INSERT OR REPLACE INTO income_statements(company_id, fiscal_year, revenue, net_loss)
            VALUES (?,?,?,?);
            """,
            (company_id, year, product + service, random.randint(-10000, 10000)),
        )


# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB with additional complexity.")
    parser.add_argument("--output", default=DB_DEFAULT_PATH, help="Path to SQLite DB file to create")
    args = parser.parse_args()

    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        cur = conn.cursor()
        # Populate Illumina first (ground-truth company)
        populate_illumina(cur)
        # Populate decoy companies
        for comp_name in COMPANIES[1:]:
            populate_random_company(cur, comp_name)
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    main()
