import argparse
import sqlite3
from datetime import date

"""
synthetic_db_generator_augmented.py
----------------------------------
This augmented version of the database generator introduces a more
realistic – and therefore more challenging – relational schema.  In
contrast to the minimal one-table design used in the basic environment
(`synthetic_db_generator.py`), the augmented version splits data across
three related tables:

1. companies   – master list of companies / tickers
2. quarters    – one row per fiscal quarter **per company**
3. prices      – one row per (quarter, price_type) tuple where
                 price_type ∈ {"high", "low", "open", "close"}

The additional indirection (company → quarter → price) means an agent
must perform several hops – first locating the company by ticker, then
finding the correct quarter row, and finally retrieving the separate
price rows needed to calculate the desired variance.

Besides the rows necessary to answer the target question about
Celanese (ticker "CE"), the generator also seeds data for several extra
companies and additional quarters to act as distractors.
"""

def create_schema(cur: sqlite3.Cursor):
    """Create all tables for the augmented schema."""
    # Drop any pre-existing tables so repeated runs overwrite cleanly.
    cur.execute("DROP TABLE IF EXISTS prices")
    cur.execute("DROP TABLE IF EXISTS quarters")
    cur.execute("DROP TABLE IF EXISTS companies")

    # 1. companies – top-level entity
    cur.execute(
        """
        CREATE TABLE companies (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT    NOT NULL UNIQUE,
            name   TEXT    NOT NULL
        )
        """
    )

    # 2. quarters – one per fiscal quarter **and** company
    cur.execute(
        """
        CREATE TABLE quarters (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id  INTEGER NOT NULL,
            label       TEXT    NOT NULL,   -- e.g. "Q3 2005 (quarter ended September 30 2005)"
            end_date    TEXT    NOT NULL,   -- ISO date string YYYY-MM-DD
            FOREIGN KEY (company_id) REFERENCES companies(id)
        )
        """
    )

    # 3. prices – separate entries for high/low/open/close, etc.
    cur.execute(
        """
        CREATE TABLE prices (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            quarter_id  INTEGER NOT NULL,
            price_type  TEXT    NOT NULL,   -- "high", "low", etc.
            price_value REAL    NOT NULL,
            FOREIGN KEY (quarter_id) REFERENCES quarters(id)
        )
        """
    )


def seed_companies(cur: sqlite3.Cursor) -> dict:
    """Insert a handful of companies and return a mapping {ticker: id}."""
    companies = [
        ("CE", "Celanese Corporation"),
        ("XYZ", "Xylon Zinc Ltd."),
        ("ABC", "Alpha Beta Company"),
    ]
    cur.executemany("INSERT INTO companies (ticker, name) VALUES (?, ?)", companies)
    # build mapping ticker -> id
    cur.execute("SELECT id, ticker FROM companies")
    return {row[1]: row[0] for row in cur.fetchall()}


def seed_quarters_and_prices(cur: sqlite3.Cursor, company_ids: dict):
    """Populate quarter + price rows for each company.

    For brevity we insert only a subset of quarters, but enough to make
    the navigation non-trivial.  The crucial data for answering the
    sample question are included under ticker "CE" for Q3-2005.
    """
    # Helper to add a complete quarter with price rows
    def add_quarter(company_ticker: str, label: str, end_date_iso: str,
                    high: float, low: float, open_p: float, close_p: float):
        company_id = company_ids[company_ticker]
        cur.execute(
            "INSERT INTO quarters (company_id, label, end_date) VALUES (?,?,?)",
            (company_id, label, end_date_iso),
        )
        quarter_id = cur.lastrowid
        price_rows = [
            (quarter_id, "high", high),
            (quarter_id, "low",  low),
            (quarter_id, "open", open_p),
            (quarter_id, "close", close_p),
        ]
        cur.executemany(
            "INSERT INTO prices (quarter_id, price_type, price_value) VALUES (?,?,?)",
            price_rows,
        )

    # ---------------------------  CE  ----------------------------------
    add_quarter("CE", "Q1 2005 (quarter ended March 31 2005)",      "2005-03-31", 18.65, 15.10, 16.50, 17.50)
    add_quarter("CE", "Q2 2005 (quarter ended June 30 2005)",       "2005-06-30", 18.16, 13.54, 15.00, 16.00)
    # Critical quarter for the task ↓↓↓
    add_quarter("CE", "Q3 2005 (quarter ended September 30 2005)",  "2005-09-30", 20.06, 15.88, 17.00, 19.00)
    add_quarter("CE", "Q4 2005 (quarter ended December 31 2005)",   "2005-12-31", 19.76, 15.58, 16.20, 17.10)
    # Extra years to distract
    add_quarter("CE", "Q3 2004 (quarter ended September 30 2004)",  "2004-09-30", 14.50, 10.20, 12.30, 13.00)
    add_quarter("CE", "Q3 2006 (quarter ended September 30 2006)",  "2006-09-30", 22.10, 18.00, 19.50, 21.30)

    # --------------------------  XYZ  ----------------------------------
    add_quarter("XYZ", "Q3 2005 (quarter ended September 30 2005)", "2005-09-30", 50.00, 45.00, 47.00, 48.50)
    add_quarter("XYZ", "Q2 2005 (quarter ended June 30 2005)",      "2005-06-30", 48.00, 41.00, 43.00, 46.00)

    # --------------------------  ABC  ----------------------------------
    add_quarter("ABC", "Q3 2005 (quarter ended September 30 2005)", "2005-09-30", 35.20, 30.15, 31.00, 34.10)


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="SQLite database file to create/overwrite",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    # 1. schema
    create_schema(cur)

    # 2. seed data
    company_ids = seed_companies(cur)
    seed_quarters_and_prices(cur, company_ids)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()