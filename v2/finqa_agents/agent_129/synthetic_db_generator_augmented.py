import argparse
import sqlite3

"""
Synthetic Database Generator (augmented version)
------------------------------------------------
This script creates a *richer* SQLite database that still contains the factual
information required to compute the cash-flow impact from Citibank’s sale of
Snap-on common stock in Q4-2013, yet introduces additional structure and noise.

Schema overview
---------------
1. periods
   id  | start_date | end_date   | fiscal_year | fiscal_quarter

2. transactions   – holds the raw share quantities that were sold within the
                    respective period (one row per period in this data set).
   id  | period_id  | shares_sold

3. average_prices – stores the weighted average selling price per share for
                    the period (kept separate to force multi-hop retrieval).
   id  | period_id  | avg_price

By splitting the original single table into three related tables and by adding
non-relevant historical periods, we make the reasoning task harder while the
true answer remains derivable via a sequence of joins / tool calls.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS periods (
            id INTEGER PRIMARY KEY,
            start_date TEXT NOT NULL,
            end_date   TEXT NOT NULL,
            fiscal_year INTEGER NOT NULL,
            fiscal_quarter INTEGER NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY,
            period_id INTEGER NOT NULL,
            shares_sold INTEGER NOT NULL,
            FOREIGN KEY (period_id) REFERENCES periods(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS average_prices (
            id INTEGER PRIMARY KEY,
            period_id INTEGER NOT NULL,
            avg_price REAL NOT NULL,
            FOREIGN KEY (period_id) REFERENCES periods(id)
        );
        """
    )

    # Helpful indices for faster lookup (and to encourage their use).
    cur.execute("CREATE INDEX IF NOT EXISTS idx_periods_year_quarter ON periods(fiscal_year, fiscal_quarter);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_transactions_period ON transactions(period_id);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_prices_period ON average_prices(period_id);")

    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert both the *relevant* and several *confusing* rows."""

    periods_rows = [
        # id, start_date,   end_date,     fiscal_year, fiscal_quarter
        (1, "2013-09-29", "2013-10-26", 2013, 4),  # overlaps Q3/Q4 – noise
        (2, "2013-10-27", "2013-11-23", 2013, 4),  # Q4 – noise (bogus price)
        (3, "2013-11-24", "2013-12-28", 2013, 4),  # Q4 – VALID (true data)
        # Additional irrelevant periods
        (4, "2013-07-01", "2013-07-31", 2013, 3),  # Q3 – ignore
        (5, "2014-01-01", "2014-01-31", 2014, 1),  # 2014 – ignore
    ]

    transactions_rows = [
        # id, period_id, shares_sold
        (1, 1, 2013),
        (2, 2, 2013),
        (3, 3, 5000),  # <-- correct quantity
        (4, 4, 1000),
        (5, 5, 1500),
    ]

    prices_rows = [
        # id, period_id, avg_price
        (1, 1, 2013.0),  # intentionally absurd price
        (2, 2, 2013.0),  # intentionally absurd price
        (3, 3, 106.32),  # <-- correct weighted average price
        (4, 4, 95.50),
        (5, 5, 110.00),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO periods (id, start_date, end_date, fiscal_year, fiscal_quarter) VALUES (?,?,?,?,?);",
        periods_rows,
    )
    cur.executemany(
        "INSERT INTO transactions (id, period_id, shares_sold) VALUES (?,?,?);",
        transactions_rows,
    )
    cur.executemany(
        "INSERT INTO average_prices (id, period_id, avg_price) VALUES (?,?,?);",
        prices_rows,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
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
