import argparse
import sqlite3
from pathlib import Path

"""
This script generates a **minimal** synthetic Sqlite database that contains only the
information required to compute the answer for the question:
    "what percentage of total cash and investments as of dec . 29 2012 was comprised of available-for-sale investments?"

Schema (very small on purpose):
    Table: cash_investments
        id              INTEGER PRIMARY KEY AUTOINCREMENT
        category        TEXT                -- e.g. "available-for-sale investments"
        report_date     TEXT                -- date in ISO format: YYYY-MM-DD
        amount_million  REAL                -- amount in millions of USD

Only two report dates are inserted (2013-12-28 and 2012-12-29) and the eight
categories that appear in the original table.
"""

# Raw data extracted from the scenario (values are in millions of USD)
RAW_DATA = [
    # (category, report_date, amount)
    ("available-for-sale investments", "2013-12-28", 18086),
    ("available-for-sale investments", "2012-12-29", 14001),
    ("cash", "2013-12-28", 854),
    ("cash", "2012-12-29", 593),
    ("equity method investments", "2013-12-28", 1038),
    ("equity method investments", "2012-12-29", 992),
    ("loans receivable", "2013-12-28", 1072),
    ("loans receivable", "2012-12-29", 979),
    ("non-marketable cost method investments", "2013-12-28", 1270),
    ("non-marketable cost method investments", "2012-12-29", 1202),
    ("reverse repurchase agreements", "2013-12-28", 800),
    ("reverse repurchase agreements", "2012-12-29", 2850),
    ("trading assets", "2013-12-28", 8441),
    ("trading assets", "2012-12-29", 5685),
    # total cash & investments rows (helpful for tools, stored for convenience)
    ("total cash and investments", "2013-12-28", 31561),
    ("total cash and investments", "2012-12-29", 26302),
]


def create_db(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # start fresh on every run

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE cash_investments (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            category        TEXT NOT NULL,
            report_date     TEXT NOT NULL,
            amount_million  REAL NOT NULL
        );
        """
    )

    # Insert raw rows
    cur.executemany(
        "INSERT INTO cash_investments (category, report_date, amount_million) VALUES (?, ?, ?);",
        RAW_DATA,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("synthetic_finance.db"),
        help="Path where the sqlite DB will be written",
    )
    args = parser.parse_args()

    create_db(args.output)
    print(f"Synthetic database created at {args.output.resolve()}")