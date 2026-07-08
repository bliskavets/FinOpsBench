import argparse
import sqlite3
from pathlib import Path
from datetime import date
import calendar

"""
Augmented synthetic-database generator.

Change-log (fix):
-----------------
The previous version tried to construct a date with `date(year, qtr * 3, 31)`.
For quarters 2 and 3 that resolves to June 31 and September 31 – invalid
calendar dates that crash the script.  We now compute **the real last day of
each quarter** using the `calendar` module.
"""

LMT_2017_QUARTERS = [1.82, 1.82, 1.82, 2.00]  # USD
LMT_2018_QUARTERS = [2.00, 2.00, 2.00, 2.20]

OTHER_COMPANIES = {
    "BA": {
        2017: [1.42, 1.42, 1.42, 1.55],
        2018: [1.71, 1.71, 1.71, 1.71],
    },
    "NOC": {
        2017: [1.00, 1.00, 1.00, 1.10],
        2018: [1.10, 1.10, 1.10, 1.20],
    },
}

SECTORS = {
    "LMT": "Aerospace & Defense",
    "BA": "Aerospace & Defense",
    "NOC": "Aerospace & Defense",
}

def _last_day_of_month(year: int, month: int) -> int:
    """Return the last calendar day for the given *year* and *month*."""
    return calendar.monthrange(year, month)[1]

def _quarter_last_date(year: int, quarter: int) -> str:
    """Return ISO date string for **the last day** of the specified quarter."""
    month = quarter * 3  # 3, 6, 9, 12
    day = _last_day_of_month(year, month)
    return date(year, month, day).isoformat()

def insert_quarterly_dividends(cur, symbol: str, year: int, quarterly_list):
    """Insert one row per quarterly dividend payment into *dividend_payments*."""
    for qtr, value in enumerate(quarterly_list, start=1):
        payment_date = _quarter_last_date(year, qtr)
        cur.execute(
            """
            INSERT INTO dividend_payments
                (company_symbol, payment_date, year, quarter, dividend_per_share)
            VALUES (?, ?, ?, ?, ?)""",
            (symbol, payment_date, year, qtr, value),
        )

def create_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Wipe old schema so reruns are idempotent
    cur.executescript(
        """
        DROP TABLE IF EXISTS stock_splits;
        DROP TABLE IF EXISTS dividend_payments;
        DROP TABLE IF EXISTS companies;
        """
    )

    cur.execute(
        """
        CREATE TABLE companies (
            symbol TEXT PRIMARY KEY,
            company_name TEXT NOT NULL,
            sector TEXT NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE dividend_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_symbol TEXT NOT NULL,
            payment_date TEXT NOT NULL,
            year INTEGER NOT NULL,
            quarter INTEGER NOT NULL,
            dividend_per_share REAL NOT NULL,
            FOREIGN KEY (company_symbol) REFERENCES companies(symbol)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE stock_splits (
            company_symbol TEXT NOT NULL,
            split_date TEXT NOT NULL,
            split_ratio TEXT NOT NULL,
            FOREIGN KEY (company_symbol) REFERENCES companies(symbol)
        )
        """
    )

    # Populate companies
    companies_data = [
        ("LMT", "Lockheed Martin Corporation", SECTORS["LMT"]),
        ("BA", "The Boeing Company", SECTORS["BA"]),
        ("NOC", "Northrop Grumman Corporation", SECTORS["NOC"]),
    ]
    cur.executemany("INSERT INTO companies VALUES (?, ?, ?)", companies_data)

    # Essential rows
    insert_quarterly_dividends(cur, "LMT", 2017, LMT_2017_QUARTERS)
    insert_quarterly_dividends(cur, "LMT", 2018, LMT_2018_QUARTERS)

    # Distractor rows
    for sym, yearly in OTHER_COMPANIES.items():
        for yr, quarters in yearly.items():
            insert_quarterly_dividends(cur, sym, yr, quarters)

    # Distractor stock splits
    cur.execute("INSERT INTO stock_splits VALUES ('BA', '2017-02-01', '2-for-1')")
    cur.execute("INSERT INTO stock_splits VALUES ('LMT', '2016-08-15', '3-for-2')")

    conn.commit()
    conn.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB (fixed).")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Output SQLite DB file path"
    )
    args = parser.parse_args()
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    create_database(out_path)