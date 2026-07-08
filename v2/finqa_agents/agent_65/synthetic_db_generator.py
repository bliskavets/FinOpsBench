import argparse
import os
import sqlite3


def create_db(db_path: str):
    """Creates a minimal SQLite database containing only the information
    required to compute the share of CIB markets net interest income in 2016.
    The schema purposefully stays simple at this stage – just one table holding
    financial metrics by year.
    """

    # Remove existing DB if present to guarantee idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Basic table for metric storage
    cur.execute(
        """
        CREATE TABLE financial_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            value REAL NOT NULL
        );
        """
    )

    # Insert the two numbers needed for the 2016 calculation
    rows = [
        (2016, "net_interest_income_managed", 47292.0),
        (2016, "cib_markets_net_interest_income", 6334.0),
    ]

    cur.executemany(
        "INSERT INTO financial_metrics (year, metric, value) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for JPM NII question.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Output SQLite database file path (default: synthetic_finance.db)",
    )

    args = parser.parse_args()
    create_db(args.output)
