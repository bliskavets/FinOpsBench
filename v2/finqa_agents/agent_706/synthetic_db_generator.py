import sqlite3
import argparse
import os

# -----------------------------------------------------------------------------
# Synthetic database generator (basic version)
# -----------------------------------------------------------------------------
# The goal of this script is to create the minimum database schema and populate
# it with the synthetic data that is strictly necessary to answer the question:
# "What portion (percentage) of the long-term debt is included in the section of
# current liabilities on the balance sheet as of December 31, 2012?"
#
# To compute this percentage the consumer of the DB needs two numbers:
#   1. Total long-term debt outstanding as of 12-31-2011 (carried into 2012).
#   2. The part of that long-term debt that becomes due within the next fiscal
#      year (and therefore is classified as a current liability).  In the
#      source disclosure, this amount corresponds to the 2013-2014 bucket.
#
# With these two numbers one can calculate:
#       percentage = amount_due_next_year / total_long_term_debt * 100
#
# This script therefore builds the smallest possible schema that exposes those
# two figures.
# -----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    """Create tables."""
    cur = conn.cursor()
    # A master table with one row per contractual-obligation type
    cur.execute(
        """
        CREATE TABLE obligations (
            id            INTEGER PRIMARY KEY,
            name          TEXT NOT NULL
        );
        """
    )

    # A detail table with the monetary amount for each time bucket
    cur.execute(
        """
        CREATE TABLE obligation_breakdown (
            obligation_id INTEGER,
            timeframe     TEXT,              -- e.g. 'total', '2012', '2013-2014', ...
            amount_mn     REAL,              -- amount in millions of USD
            FOREIGN KEY (obligation_id) REFERENCES obligations(id)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic data that will be queried later on."""
    cur = conn.cursor()

    # Insert the obligation type we care about
    cur.execute("INSERT INTO obligations (name) VALUES (?)", ("long-term debt",))
    obligation_id = cur.lastrowid

    # Insert the different time buckets (figures taken from the scenario)
    data = [
        (obligation_id, "total",       1859),  # $ 1,859 million total long-term debt
        (obligation_id, "2012",         29),   # $    29 million due in 2012
        (obligation_id, "2013-2014",   129),   # $   129 million due in 2013-2014 ➊
        (obligation_id, "2015-2016",   396),
        (obligation_id, "2017+",      1305),
    ]
    cur.executemany(
        "INSERT INTO obligation_breakdown (obligation_id, timeframe, amount_mn) VALUES (?,?,?)",
        data,
    )
    conn.commit()


def generate_database(path: str):
    # Remove existing file to ensure idempotency
    if os.path.exists(path):
        os.remove(path)
    conn = sqlite3.connect(path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite DB should be stored.",
    )
    args = parser.parse_args()

    generate_database(args.output)
