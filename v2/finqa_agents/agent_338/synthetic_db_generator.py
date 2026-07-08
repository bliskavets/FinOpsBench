import argparse
import sqlite3
from datetime import datetime

"""Synthetic Database Generator
This script creates a minimal Sqlite database that contains the historical
stock-performance values needed to compute the 2002 → 2003 rate of return for
Global Payments.

Schema (very small on purpose – only data strictly required by the current
question is inserted):

Table: stock_performance
    id INTEGER PRIMARY KEY AUTOINCREMENT
    as_of DATE           -- May-31 fiscal-year end encoded as ISO date string
    ticker TEXT          -- e.g. "GPN" for Global Payments (simplified)
    series_name TEXT     -- Human readable series name (e.g. "global payments")
    value REAL           -- Index value (base = 100 on 2002-05-31)

Only the two rows that matter are inserted so that later tools may retrieve
start & end values separately and combine them in Python.
"""

# ---------------------------------------------------------------------------
# Helper – ensure we always store our canonical date for May-31 YYYY
# ---------------------------------------------------------------------------

def fiscal_year_end(year: int) -> str:
    """Return ISO 8601 date string for May-31 of the given calendar year."""
    return datetime(year, 5, 31).strftime("%Y-%m-%d")


# ---------------------------------------------------------------------------
# Core generator
# ---------------------------------------------------------------------------

def create_db(path: str) -> None:
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop if exists (idempotent)
    cur.execute("DROP TABLE IF EXISTS stock_performance")

    cur.execute(
        """
        CREATE TABLE stock_performance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            as_of DATE NOT NULL,
            ticker TEXT NOT NULL,
            series_name TEXT NOT NULL,
            value REAL NOT NULL
        )
        """
    )

    # Insert the two necessary data points for Global Payments
    data = [
        (fiscal_year_end(2002), "GPN", "global payments", 100.00),
        (fiscal_year_end(2003), "GPN", "global payments", 94.20),
    ]

    cur.executemany(
        "INSERT INTO stock_performance (as_of, ticker, series_name, value) VALUES (?,?,?,?)",
        data,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI wrapper
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate synthetic finance database for stock performance data."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the Sqlite db will be written.",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
