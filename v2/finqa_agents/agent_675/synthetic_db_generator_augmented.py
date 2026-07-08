import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py (FIXED VERSION)
---------------------------------------------------
The original augmented database generator failed because it tried to insert
rows that reference columns (e.g., company_id) that do **not** exist in a
pre-existing database created by the *minimal* generator.  SQLite kept the old
schema because the statement used was `CREATE TABLE IF NOT EXISTS ...`, so the
"dividends" table without the new columns remained untouched, which resulted in
an `OperationalError` during data insertion.

This revised script ensures a **fresh build** each time by deleting the target
DB file when it already exists.  That guarantees the new (richer) schema is
created from scratch, avoiding column-mismatch errors.

No changes to the logical schema or seed data were required – only the build
procedure has been hardened.
"""

DB_PATH_DEFAULT = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

def _create_schema(con: sqlite3.Connection) -> None:
    cur = con.cursor()

    # ---------------------------- companies ----------------------------
    cur.execute(
        """
        CREATE TABLE companies (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker  TEXT UNIQUE NOT NULL,
            name    TEXT
        );
        """
    )

    # ------------------------- dividend_types -------------------------
    cur.execute(
        """
        CREATE TABLE dividend_types (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            type_name   TEXT UNIQUE NOT NULL
        );
        """
    )

    # ---------------------------- dividends ---------------------------
    cur.execute(
        """
        CREATE TABLE dividends (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id          INTEGER NOT NULL,
            dividend_type_id    INTEGER NOT NULL,
            announcement_date   TEXT NOT NULL,
            record_date         TEXT NOT NULL,
            per_share_amount    REAL NOT NULL,
            description         TEXT,
            FOREIGN KEY(company_id)       REFERENCES companies(id),
            FOREIGN KEY(dividend_type_id) REFERENCES dividend_types(id)
        );
        """
    )

    # -------------------------- holder_records -------------------------
    cur.execute(
        """
        CREATE TABLE holder_records (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id      INTEGER NOT NULL,
            reference_date  TEXT NOT NULL,
            holder_count    INTEGER NOT NULL,
            note            TEXT,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
        """
    )

    # ----------------------------- noise ------------------------------
    cur.execute(
        """
        CREATE TABLE price_history (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id  INTEGER NOT NULL,
            trade_date  TEXT NOT NULL,
            close_price REAL NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE board_meetings (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id      INTEGER NOT NULL,
            meeting_date    TEXT NOT NULL,
            summary         TEXT,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
        """
    )

    con.commit()

# ---------------------------------------------------------------------------
# Seed helpers
# ---------------------------------------------------------------------------

def _seed_companies(cur: sqlite3.Cursor):
    rows = [
        ("CMKTX", "Chemokinetix Corp."),
        ("XYZC", "Xylophone Zinc Co."),
        ("ABCD", "Alpha-Beta Capital Dynamics"),
    ]
    cur.executemany("INSERT INTO companies (ticker, name) VALUES (?, ?);", rows)


def _seed_dividend_types(cur: sqlite3.Cursor):
    cur.executemany(
        "INSERT INTO dividend_types (type_name) VALUES (?);",
        [("quarterly",), ("special",), ("interim",)],
    )


def _get_type_id(cur: sqlite3.Cursor, type_name: str) -> int:
    cur.execute("SELECT id FROM dividend_types WHERE type_name = ?;", (type_name,))
    return int(cur.fetchone()[0])


def _get_company_id(cur: sqlite3.Cursor, ticker: str) -> int:
    cur.execute("SELECT id FROM companies WHERE ticker = ?;", (ticker,))
    return int(cur.fetchone()[0])


def _seed_dividends(cur: sqlite3.Cursor):
    q_id = _get_type_id(cur, "quarterly")
    s_id = _get_type_id(cur, "special")

    cmktx_id = _get_company_id(cur, "CMKTX")
    xyzc_id = _get_company_id(cur, "XYZC")

    cmktx_rows = [
        (cmktx_id, q_id, "2009-11-15", "2009-12-01", 0.05, "Initial quarterly dividend Q4-2009"),
        (cmktx_id, q_id, "2010-01-15", "2010-03-31", 0.07, "Quarterly dividend Q1-2010"),
        (cmktx_id, q_id, "2011-10-17", "2011-12-31", 0.09, "Quarterly dividend Q4-2011"),
        (cmktx_id, s_id, "2011-12-15", "2011-12-28", 0.50, "One-off special dividend (noise)"),
        # Relevant dividend (latest before 2012-02-12)
        (cmktx_id, q_id, "2012-01-20", "2012-02-16", 0.11, "Quarterly dividend approved Jan-2012 payable Mar-2012"),
        # Future dividend (noise)
        (cmktx_id, q_id, "2012-02-25", "2012-03-31", 0.12, "Quarterly dividend Q1-2012 (future/noise)"),
    ]

    xyzc_rows = [
        (xyzc_id, q_id, "2012-01-05", "2012-01-20", 0.03, "XYZC quarterly"),
        (xyzc_id, s_id, "2012-02-10", "2012-02-28", 0.20, "XYZC special"),
    ]

    cur.executemany(
        """
        INSERT INTO dividends (
            company_id, dividend_type_id, announcement_date, record_date, per_share_amount, description
        ) VALUES (?, ?, ?, ?, ?, ?);
        """,
        cmktx_rows + xyzc_rows,
    )


def _seed_holder_records(cur: sqlite3.Cursor):
    cmktx_id = _get_company_id(cur, "CMKTX")
    xyzc_id = _get_company_id(cur, "XYZC")

    cmktx_rows = [
        (cmktx_id, "2011-08-15", 40, "Mid-2011 disclosure"),
        (cmktx_id, "2012-02-10", 41, "Latest disclosure prior to valuation date"),  # relevant
        (cmktx_id, "2012-02-16", 41, "10-K disclosure (after valuation date)"),
    ]

    xyzc_rows = [
        (xyzc_id, "2012-02-10", 512, "XYZC shareholder base (noise)"),
    ]

    cur.executemany(
        "INSERT INTO holder_records (company_id, reference_date, holder_count, note) VALUES (?, ?, ?, ?);",
        cmktx_rows + xyzc_rows,
    )

# ---------------------------- noise tables ----------------------------

def _seed_noise(cur: sqlite3.Cursor):
    cmktx_id = _get_company_id(cur, "CMKTX")

    # price history (irrelevant)
    prices = [
        (cmktx_id, "2012-02-10", 32.10),
        (cmktx_id, "2012-02-11", 32.40),
        (cmktx_id, "2012-02-12", 32.65),
    ]
    cur.executemany(
        "INSERT INTO price_history (company_id, trade_date, close_price) VALUES (?, ?, ?);",
        prices,
    )

    # board meetings (irrelevant)
    meetings = [
        (cmktx_id, "2012-01-18", "Quarterly dividend declared"),
    ]
    cur.executemany(
        "INSERT INTO board_meetings (company_id, meeting_date, summary) VALUES (?, ?, ?);",
        meetings,
    )

# ---------------------------------------------------------------------------
# DB Builder
# ---------------------------------------------------------------------------

def build_database(db_path: str = DB_PATH_DEFAULT):
    db_path = Path(db_path)

    # Ensure we work with a *fresh* database so schema mismatches cannot occur
    if db_path.exists():
        db_path.unlink()

    db_path.parent.mkdir(parents=True, exist_ok=True)

    con = sqlite3.connect(str(db_path))
    try:
        _create_schema(con)
        cur = con.cursor()
        _seed_companies(cur)
        _seed_dividend_types(cur)
        _seed_dividends(cur)
        _seed_holder_records(cur)
        _seed_noise(cur)
        con.commit()
    finally:
        con.close()

# ---------------------------------------------------------------------------
# CLI wrapper
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB (fixed version)")
    parser.add_argument(
        "--output",
        default=DB_PATH_DEFAULT,
        help="Destination path for the SQLite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic finance database created at: {args.output}")


if __name__ == "__main__":
    main()
