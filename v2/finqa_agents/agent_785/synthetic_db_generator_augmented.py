import argparse
import random
import sqlite3
from typing import List, Tuple

# ---------------------------------------------------------------------------
# synthetic_db_generator_augmented.py  –––  FIXED VERSION
# ---------------------------------------------------------------------------
# The previous version failed if a *minimal* database had already been created
# under the same filename (``synthetic_finance.db``).  The pre-existing schema
# lacked a ``company_id`` column in ``shareholder_return`` which caused an
# OperationalError once we attempted to insert using the new, richer schema.
#
# The corrected script first **drops** any tables that may already exist so we
# can recreate them with the desired augmented schema.  This guarantees that
# the script is idempotent and safe to run even if a prior, incompatible
# database version is present.
# ---------------------------------------------------------------------------

APPLE_SERIES: List[Tuple[int, int]] = [
    (2008, 100),
    (2009, 163),
    (2010, 250),
    (2011, 335),
    (2012, 589),
    (2013, 431),
]

OTHER_COMPANIES = {
    "Microsoft Corp.": {
        2008: 100,
        2009: 94,
        2010: 115,
        2011: 120,
        2012: 132,
        2013: 180,
    },
    "Alphabet Inc.": {
        2008: 100,
        2009: 105,
        2010: 140,
        2011: 161,
        2012: 190,
        2013: 230,
    },
}

INDICES = {
    "S&P 500 Index": [93, 103, 104, 135, 161],
    "S&P Computer Hardware Index": [118, 140, 159, 255, 197],
    "Dow Jones U.S. Technology Supersector Index": [111, 124, 128, 166, 175],
}

START_YEAR = 2009  # index synthetic data starts at 2009 (immediately after 2008)

# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

def _drop_existing_tables(conn: sqlite3.Connection) -> None:
    """Drop prior tables (if any) so we can rebuild with the augmented schema."""
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = OFF;  -- temporarily disable FK checks during DROP

        DROP TABLE IF EXISTS dividends;
        DROP TABLE IF EXISTS index_return;
        DROP TABLE IF EXISTS shareholder_return;
        DROP TABLE IF EXISTS stock_indices;
        DROP TABLE IF EXISTS companies;

        PRAGMA foreign_keys = ON;
        """
    )
    conn.commit()


def build_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE companies (
            company_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT UNIQUE NOT NULL,
            sector       TEXT
        );

        CREATE TABLE shareholder_return (
            company_id   INTEGER NOT NULL,
            fiscal_year  INTEGER NOT NULL,
            value        INTEGER NOT NULL,
            PRIMARY KEY (company_id, fiscal_year),
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        );

        CREATE TABLE stock_indices (
            index_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            index_name TEXT UNIQUE NOT NULL,
            category   TEXT
        );

        CREATE TABLE index_return (
            index_id    INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            value       INTEGER NOT NULL,
            PRIMARY KEY (index_id, fiscal_year),
            FOREIGN KEY (index_id) REFERENCES stock_indices(index_id)
        );

        CREATE TABLE dividends (
            company_id  INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            dividend    REAL NOT NULL,
            PRIMARY KEY (company_id, fiscal_year),
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        );
        """
    )
    conn.commit()

# ---------------------------------------------------------------------------
# Data-population helpers
# ---------------------------------------------------------------------------

def _insert_company(cur: sqlite3.Cursor, name: str, sector: str = None) -> int:
    cur.execute(
        "INSERT OR IGNORE INTO companies (company_name, sector) VALUES (?, ?);",
        (name, sector),
    )
    cur.execute("SELECT company_id FROM companies WHERE company_name = ?;", (name,))
    return cur.fetchone()[0]


def populate_companies_and_returns(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Apple data
    apple_id = _insert_company(cur, "Apple Inc.", "Technology")
    cur.executemany(
        "INSERT OR REPLACE INTO shareholder_return (company_id, fiscal_year, value) VALUES (?, ?, ?);",
        [(apple_id, yr, val) for yr, val in APPLE_SERIES],
    )

    # Other companies (distractors)
    for comp_name, year_dict in OTHER_COMPANIES.items():
        comp_id = _insert_company(cur, comp_name, "Technology")
        cur.executemany(
            "INSERT OR REPLACE INTO shareholder_return (company_id, fiscal_year, value) VALUES (?, ?, ?);",
            [(comp_id, y, v) for y, v in year_dict.items()],
        )

    conn.commit()


def populate_indices(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    for idx_name, values in INDICES.items():
        cur.execute(
            "INSERT OR IGNORE INTO stock_indices (index_name, category) VALUES (?, ?);",
            (idx_name, "Benchmark"),
        )
        # Retrieve index_id regardless of whether row was newly inserted or existed.
        cur.execute("SELECT index_id FROM stock_indices WHERE index_name = ?;", (idx_name,))
        idx_id = cur.fetchone()[0]

        rows = [
            (idx_id, START_YEAR + i, val) for i, val in enumerate(values)
        ]  # years 2009-2013
        cur.executemany(
            "INSERT OR REPLACE INTO index_return (index_id, fiscal_year, value) VALUES (?, ?, ?);",
            rows,
        )

    conn.commit()


def populate_dividends(conn: sqlite3.Connection) -> None:
    """Generate random but plausible dividend data as distraction."""
    cur = conn.cursor()
    cur.execute("SELECT company_id FROM companies;")
    company_ids = [cid for (cid,) in cur.fetchall()]

    rows = []
    for cid in company_ids:
        for year in range(2008, 2014):
            rows.append((cid, year, round(random.uniform(0, 5), 2)))

    cur.executemany(
        "INSERT OR REPLACE INTO dividends (company_id, fiscal_year, dividend) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()

# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Create the augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        _drop_existing_tables(conn)  # NEW: ensure clean slate
        build_schema(conn)
        populate_companies_and_returns(conn)
        populate_indices(conn)
        populate_dividends(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
