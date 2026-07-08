import argparse
import sqlite3
from datetime import date

"""
This script creates a tiny SQLite database that is sufficient to answer the
question:
    "As of December 31, 2015, what was the percentage of the loans extended
     under home equity lines of credit in Citi’s home equity loan portfolio?"

Only the data strictly necessary for computing the correct answer is created.
The database contains one table – `home_equity_portfolio` – which stores, for
a given balance-sheet date, the total portfolio size, the notional of
fixed-rate home equity loans, and the notional of loans extended under home
equity lines of credit (HELOCs).

The calculation an agent must ultimately perform is:
    percentage_HELOC = HELOC_notional / total_portfolio * 100
Using the record dated 2015-12-31.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS home_equity_portfolio (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            as_of_date TEXT NOT NULL,
            total_portfolio_bil REAL NOT NULL,      -- total portfolio in billions
            fixed_rate_bil     REAL NOT NULL,      -- fixed-rate home equity loans (billions)
            heloc_bil          REAL NOT NULL       -- HELOCs (billions)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Data extracted from the scenario description
    # As of 2015-12-31:
    #   total portfolio = 22.8 bn
    #   fixed-rate      = 6.3  bn
    #   HELOC           = 16.5 bn
    cur.execute(
        """
        INSERT INTO home_equity_portfolio (as_of_date, total_portfolio_bil, fixed_rate_bil, heloc_bil)
        VALUES (?, ?, ?, ?);
        """,
        (date(2015, 12, 31).isoformat(), 22.8, 6.3, 16.5)
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written"
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()