import argparse
import os
import sqlite3


def create_database(db_path: str):
    """Create a minimal SQLite database with only the entries needed to answer
    the outstanding-shares question (net income and EPS)."""

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # One table for headline income-statement metrics
    cur.execute(
        """
        CREATE TABLE income_statement (
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,          -- e.g. 'net_income', 'net_revenue'
            amount REAL NOT NULL,          -- numeric value
            unit TEXT NOT NULL,            -- e.g. 'thousands'
            PRIMARY KEY (year, metric)
        )
        """
    )

    # Separate table for earnings-per-share figures
    cur.execute(
        """
        CREATE TABLE earnings_per_share (
            year INTEGER NOT NULL,
            eps_type TEXT NOT NULL,        -- 'basic', 'diluted', etc.
            eps REAL NOT NULL,             -- dollars per share
            PRIMARY KEY (year, eps_type)
        )
        """
    )

    # ------------------------------------------------------------------
    # Populate with only the facts needed to compute the answer.
    # Monetary amounts follow the disclosure: "in thousands, except per share data".
    # ------------------------------------------------------------------

    # Income-statement line items (amounts in thousands of dollars)
    cur.execute(
        "INSERT INTO income_statement (year, metric, amount, unit) VALUES (2007, 'net_income', 62600, 'thousands')"
    )
    cur.execute(
        "INSERT INTO income_statement (year, metric, amount, unit) VALUES (2007, 'net_revenue', 1472400, 'thousands')"
    )

    # EPS figures (exact dollars per share)
    cur.execute(
        "INSERT INTO earnings_per_share (year, eps_type, eps) VALUES (2007, 'basic', 0.52)"
    )
    cur.execute(
        "INSERT INTO earnings_per_share (year, eps_type, eps) VALUES (2007, 'diluted', 0.50)"
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to write the generated SQLite database",
    )
    args = parser.parse_args()

    # Overwrite if the DB already exists
    if os.path.exists(args.output):
        os.remove(args.output)

    create_database(args.output)
