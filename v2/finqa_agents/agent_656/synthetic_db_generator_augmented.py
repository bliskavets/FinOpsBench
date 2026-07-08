import argparse
import sqlite3
from pathlib import Path
from datetime import date

"""
Augmented synthetic-finance database generator  
------------------------------------------------
The augmented version introduces a few additional tables and many more rows in
order to increase the amount of irrelevant information the agent has to sift
through.  The data that is STRICTLY necessary to answer the target question is
still present, but it is now buried in a deeper schema.

Schema
======
1. accounts
   ----------
   id            INTEGER  PRIMARY KEY
   account_name  TEXT     (e.g. "Warranty Reserve")
   account_type  TEXT     (e.g. "liability")

2. fiscal_years
   -------------
   fiscal_year   INTEGER  PRIMARY KEY  – label (e.g. 2006)
   start_date    TEXT     ISO          – first calendar day of FY
   end_date      TEXT     ISO          – last calendar day of FY

3. warranty_reserve_transactions
   ---------------------------------
   id            INTEGER  PRIMARY KEY AUTOINCREMENT
   fiscal_year   INTEGER  REFERENCES fiscal_years(fiscal_year)
   account_id    INTEGER  REFERENCES accounts(id)
   txn_type      TEXT     CHECK( txn_type IN
                         ("opening", "addition", "repair", "closing") )
   amount        REAL     – signed value (thousands)

4. sales_orders (completely irrelevant but adds noise)
   -------------
   id            INTEGER  PRIMARY KEY
   order_date    TEXT
   revenue       REAL

Note that only the first three tables are *essential*; the 4th one is a piece
of purely distractor information.
"""


# ---------------------------------------------------------------------------
# Creation helpers
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS accounts (
            id            INTEGER PRIMARY KEY,
            account_name  TEXT UNIQUE NOT NULL,
            account_type  TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS fiscal_years (
            fiscal_year  INTEGER PRIMARY KEY,
            start_date   TEXT NOT NULL,
            end_date     TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS warranty_reserve_transactions (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year  INTEGER NOT NULL,
            account_id   INTEGER NOT NULL,
            txn_type     TEXT NOT NULL,
            amount       REAL NOT NULL,
            FOREIGN KEY (fiscal_year) REFERENCES fiscal_years(fiscal_year),
            FOREIGN KEY (account_id)  REFERENCES accounts(id)
        );

        -- purely decorative / noise
        CREATE TABLE IF NOT EXISTS sales_orders (
            id         INTEGER PRIMARY KEY,
            order_date TEXT,
            revenue    REAL
        );
        """
    )
    conn.commit()


def populate_accounts(conn: sqlite3.Connection) -> int:
    """Insert a few GL accounts and return the id of the Warranty Reserve
    account so that we can reference it later."""
    cur = conn.cursor()
    cur.executemany(
        """INSERT OR IGNORE INTO accounts (id, account_name, account_type)
                VALUES (?, ?, ?);""",
        [
            (1, "Warranty Reserve", "liability"),
            (2, "Cash", "asset"),
            (3, "Accounts Receivable", "asset"),
            (4, "Sales Revenue", "income"),
        ],
    )
    conn.commit()
    return 1  # Warranty Reserve id


def populate_fiscal_years(conn: sqlite3.Connection):
    cur = conn.cursor()
    rows = [
        (2004, "2004-01-01", "2004-12-31"),
        (2005, "2005-01-01", "2005-12-31"),
        (2006, "2006-01-01", "2006-12-31"),
        (2007, "2007-01-01", "2007-12-31"),
        (2008, "2008-01-01", "2008-12-31"),
    ]
    cur.executemany(
        """INSERT OR IGNORE INTO fiscal_years (fiscal_year, start_date, end_date)
               VALUES (?, ?, ?);""",
        rows,
    )
    conn.commit()


def populate_warranty_transactions(conn: sqlite3.Connection, warranty_acc_id: int):
    """Populate warranty reserve transactions for several years.  Balances are
    expressed in *thousands* of dollars and mirror the markdown table from the
    scenario narrative."""

    def year_rows(year, opening, additions, repairs, closing):
        return [
            (year, warranty_acc_id, "opening", opening),
            (year, warranty_acc_id, "addition", additions),
            (year, warranty_acc_id, "repair", repairs),
            (year, warranty_acc_id, "closing", closing),
        ]

    data = []
    data += year_rows(2004, 600, 240, -60, 780)    # irrelevant year
    data += year_rows(2005, 780,  10, -39, 751)    # irrelevant
    data += year_rows(2006, 751, 1379, -1134, 996)  # <— RELEVANT YEAR
    data += year_rows(2007, 996, 4939, -2219, 3716)  # noise
    data += year_rows(2008, 3716, 13044, -8557, 8203)  # noise

    cur = conn.cursor()
    cur.executemany(
        """INSERT INTO warranty_reserve_transactions
               (fiscal_year, account_id, txn_type, amount)
               VALUES (?, ?, ?, ?);""",
        data,
    )
    conn.commit()


def populate_noise_sales(conn: sqlite3.Connection):
    """Generate a pile of random sales orders.  They are completely irrelevant
    but increase the DB size and are meant to mislead a poorly-designed agent."""
    cur = conn.cursor()
    rows = [
        (i, str(date(2006 + (i // 365), 1 + (i % 12), 1 + (i % 28))), (i % 500) * 1.17)
        for i in range(1, 600)  # 600 noise rows
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO sales_orders (id, order_date, revenue) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance database (warranty reserve scenario)."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="SQLite DB file to create/overwrite.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # always build afresh

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        warranty_acc_id = populate_accounts(conn)
        populate_fiscal_years(conn)
        populate_warranty_transactions(conn, warranty_acc_id)
        populate_noise_sales(conn)  # filler data
    finally:
        conn.close()


if __name__ == "__main__":
    main()
