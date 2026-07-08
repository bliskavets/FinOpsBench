import argparse
import os
import sqlite3
from pathlib import Path

"""synthetic_db_generator_augmented.py

Creates a *richer* SQLite database than the minimal one initially provided.  The
schema is split across multiple related tables (companies, line_items,
financials) and contains additional rows and entities that are **not** required
for the benchmark question, thereby increasing the search space for a tool-
calling agent.
"""

DB_FILENAME = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def create_connection(db_path: str) -> sqlite3.Connection:
    """Return a brand-new connection to the SQLite DB, ensuring the directory exists."""
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(db_path)


def init_schema(conn: sqlite3.Connection):
    """Create the database schema consisting of three tables and helpful indexes."""
    cur = conn.cursor()

    # Drop existing tables to make the script idempotent.
    cur.executescript(
        """
        DROP TABLE IF EXISTS financials;
        DROP TABLE IF EXISTS line_items;
        DROP TABLE IF EXISTS companies;
        """
    )

    # Core dimensions.
    cur.execute(
        """
        CREATE TABLE companies (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT NOT NULL UNIQUE
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE line_items (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            code        TEXT NOT NULL UNIQUE,  -- machine-friendly identifier (snake_case)
            description TEXT NOT NULL          -- human-readable label
        )
        """
    )

    # Fact table.
    cur.execute(
        """
        CREATE TABLE financials (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id    INTEGER NOT NULL,
            line_item_id  INTEGER NOT NULL,
            year          INTEGER NOT NULL,
            amount_mn_usd REAL NOT NULL,  -- amount in *millions* of USD

            FOREIGN KEY(company_id)   REFERENCES companies(id),
            FOREIGN KEY(line_item_id) REFERENCES line_items(id)
        )
        """
    )

    # Performance-boosting indexes (helpful when the DB grows large).
    cur.execute("CREATE INDEX idx_financials_lookup ON financials(company_id, line_item_id, year)")
    conn.commit()


def _insert_dimension_rows(cur: sqlite3.Cursor):
    """Populate the dimension tables (companies, line_items)."""
    companies = [
        ("Fidelity National Information Services, Inc."),  # id 1 (target)
        ("Acme Corporation"),
        ("Globex Inc."),
    ]
    cur.executemany("INSERT INTO companies (name) VALUES (?)", [(c,) for c in companies])

    # Core line-items relevant to *trade receivables* + a handful of distractors.
    line_items = [
        ("total_trade_receivables_net", "Total Trade Receivables, Net"),             # id ≈1
        ("total_trade_receivables", "Total Trade Receivables (Gross)"),             # distractor
        ("allowance_for_doubtful_accounts", "Allowance for Doubtful Accounts"),      # distractor
        ("cash_and_cash_equivalents", "Cash and Cash Equivalents"),                  # distractor
        ("total_assets", "Total Assets"),                                            # distractor
    ]
    cur.executemany("INSERT INTO line_items (code, description) VALUES (?, ?)", line_items)


def _lookup_id(cur: sqlite3.Cursor, table: str, column: str, value: str) -> int:
    """Utility to fetch the surrogate ID for (table.column == value)."""
    cur.execute(f"SELECT id FROM {table} WHERE {column} = ?", (value,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"Value '{value}' not found in {table}.{column} while populating data.")
    return row[0]


def populate_data(conn: sqlite3.Connection):
    """Insert *both* relevant and irrelevant numeric data for multiple companies / years."""
    cur = conn.cursor()
    _insert_dimension_rows(cur)

    # ---------------------------------------------------------------------
    # Prepare IDs for ease of reference.
    # ---------------------------------------------------------------------
    fis_id = _lookup_id(cur, "companies", "name", "Fidelity National Information Services, Inc.")
    acme_id = _lookup_id(cur, "companies", "name", "Acme Corporation")
    globex_id = _lookup_id(cur, "companies", "name", "Globex Inc.")

    ttrn_id = _lookup_id(cur, "line_items", "code", "total_trade_receivables_net")
    gross_id = _lookup_id(cur, "line_items", "code", "total_trade_receivables")
    allowance_id = _lookup_id(cur, "line_items", "code", "allowance_for_doubtful_accounts")
    cash_id = _lookup_id(cur, "line_items", "code", "cash_and_cash_equivalents")
    assets_id = _lookup_id(cur, "line_items", "code", "total_assets")

    # ---------------------------------------------------------------------
    # Ground-truth numbers for the *target* company & line-item.
    # ---------------------------------------------------------------------
    fis_ttrn_rows = [
        # (company_id,   line_item_id, year, amount_mn_usd)
        (fis_id, ttrn_id, 2014, 1800),
        (fis_id, ttrn_id, 2015, 1731),  # prior year (old)
        (fis_id, ttrn_id, 2016, 1639),  # current year (new)
        (fis_id, ttrn_id, 2017, 1600),  # extra data (noise)
    ]

    # Additional financial data to *distract* the agent (same company, other lines).
    fis_distractors = [
        (fis_id, gross_id,      2015, 1772),
        (fis_id, gross_id,      2016, 1680),
        (fis_id, allowance_id,  2015,  -41),
        (fis_id, allowance_id,  2016,  -41),
        (fis_id, cash_id,       2015,  950),
        (fis_id, cash_id,       2016,  875),
        (fis_id, assets_id,     2015,  30000),
        (fis_id, assets_id,     2016,  31000),
    ]

    # Entirely different companies with overlapping years / line-items.
    other_companies_rows = []
    for cid in (acme_id, globex_id):
        for year in (2014, 2015, 2016, 2017):
            other_companies_rows.extend([
                (cid, ttrn_id,     year, 1000 + 10 * year + cid),
                (cid, gross_id,    year, 1200 + 8 * year + cid),
                (cid, allowance_id,year,  -30 - year % 5),
                (cid, cash_id,     year,  500 + 5 * year + cid),
            ])

    # Consolidate & insert.
    all_rows = fis_ttrn_rows + fis_distractors + other_companies_rows
    cur.executemany(
        """
        INSERT INTO financials (company_id, line_item_id, year, amount_mn_usd)
        VALUES (?, ?, ?, ?)
        """,
        all_rows,
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite DB with richer schema and distractor data.")
    parser.add_argument(
        "--output",
        default=DB_FILENAME,
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Re-create database from scratch for reproducibility.
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = create_connection(args.output)
    try:
        init_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
