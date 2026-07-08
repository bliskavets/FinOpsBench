import argparse
import sqlite3
from typing import List, Tuple

# -------------------------------------------------------------
# Helper to create and populate an augmented synthetic database
# -------------------------------------------------------------

def create_tables(cur: sqlite3.Cursor):
    """Create the schema for a richer finance database that models
    issuer-share-repurchase activity together with some distracting data.
    """

    # Core tables that are *actually* needed by the tools / plan ----------

    # Each share-repurchase authorisation period (e.g. 2012-Q4 blocks)
    cur.execute("DROP TABLE IF EXISTS repurchase_periods")
    cur.execute(
        """
        CREATE TABLE repurchase_periods (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            period_start  DATE    NOT NULL,
            period_end    DATE    NOT NULL
        )
        """
    )

    # Summary numbers that the company discloses for every period
    cur.execute("DROP TABLE IF EXISTS repurchase_summaries")
    cur.execute(
        """
        CREATE TABLE repurchase_summaries (
            id                            INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id                     INTEGER NOT NULL,
            shares_purchased              INTEGER NOT NULL,
            average_price_per_share       REAL    NOT NULL,
            shares_purchased_program      INTEGER NOT NULL,
            amount_available_millions     REAL    NOT NULL,
            FOREIGN KEY(period_id) REFERENCES repurchase_periods(id)
        )
        """
    )

    # -----------------------------------------------------------
    # Extra / noisy tables that will not be required by the plan
    # -----------------------------------------------------------

    # Daily closing share price history (distractor)
    cur.execute("DROP TABLE IF EXISTS stock_prices")
    cur.execute(
        """
        CREATE TABLE stock_prices (
            trade_date DATE PRIMARY KEY,
            closing_price REAL NOT NULL
        )
        """
    )

    # Treasury-share movements unrelated to the question (distractor)
    cur.execute("DROP TABLE IF EXISTS treasury_transactions")
    cur.execute(
        """
        CREATE TABLE treasury_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            txn_date  DATE    NOT NULL,
            txn_type  TEXT    NOT NULL CHECK (txn_type IN ('issue','repurchase')),
            shares    INTEGER NOT NULL,
            price     REAL    NOT NULL
        )
        """
    )


def insert_period(cur: sqlite3.Cursor, start: str, end: str) -> int:
    """Insert a repurchase period and return its row id."""
    cur.execute(
        "INSERT INTO repurchase_periods (period_start, period_end) VALUES (?, ?)",
        (start, end),
    )
    return cur.lastrowid


def insert_summary(cur: sqlite3.Cursor, period_id: int, shares: int, avg_price: float,
                   shares_program: int, avail_mn: float):
    cur.execute(
        """
        INSERT INTO repurchase_summaries (
            period_id, shares_purchased, average_price_per_share,
            shares_purchased_program, amount_available_millions)
        VALUES (?, ?, ?, ?, ?)
        """,
        (period_id, shares, avg_price, shares_program, avail_mn),
    )


def populate_core_data(cur: sqlite3.Cursor):
    """Populate the required 2012-Q4 periods plus a handful of decoy rows."""

    # --- Periods that matter for the answer --------------------------------
    q4_periods: List[Tuple[str, str, int, float, int, float]] = [
        # (start, end, shares, avg_price, shares_prog, avail_mn)
        ("2012-10-01", "2012-10-28", 842_445, 93.38, 842_445, 2522.0),
        ("2012-10-29", "2012-11-25", 872_973, 90.86, 872_973, 2443.0),
        ("2012-11-26", "2012-12-31", 1_395_288, 92.02, 1_395_288, 2315.0),
    ]

    for start, end, shares, avg_price, shares_prog, avail in q4_periods:
        pid = insert_period(cur, start, end)
        insert_summary(cur, pid, shares, avg_price, shares_prog, avail)

    # --- Additional noise: historical & future periods --------------------
    noise_periods: List[Tuple[str, str, int, float, int, float]] = [
        ("2011-12-01", "2011-12-31", 500_000, 80.00, 500_000, 3100.0),
        ("2013-12-01", "2013-12-31", 1_000_000, 95.00, 1_000_000, 1500.0),
        ("2014-01-01", "2014-01-31", 750_000, 100.25, 750_000, 1200.0),
    ]

    for start, end, shares, avg_price, shares_prog, avail in noise_periods:
        pid = insert_period(cur, start, end)
        insert_summary(cur, pid, shares, avg_price, shares_prog, avail)


    # Add a few rows into the distracting tables ---------------------------
    stock_rows = [
        ("2012-12-03", 91.40),
        ("2012-12-10", 92.10),
        ("2012-12-17", 90.95),
        ("2012-12-24", 91.80),
    ]
    cur.executemany(
        "INSERT INTO stock_prices (trade_date, closing_price) VALUES (?, ?)",
        stock_rows,
    )

    treasury_txns = [
        ("2012-06-15", "issue",      200_000,  88.00),
        ("2012-09-10", "repurchase", 100_000,  91.50),
        ("2013-03-05", "issue",      300_000,  97.25),
    ]
    cur.executemany(
        "INSERT INTO treasury_transactions (txn_date, txn_type, shares, price) VALUES (?, ?, ?, ?)",
        treasury_txns,
    )


def create_db(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    create_tables(cur)
    populate_core_data(cur)
    conn.commit()
    conn.close()


# -------------------------------------------------------------
# CLI entry-point so that the script can be invoked standalone
# -------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite DB file")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
