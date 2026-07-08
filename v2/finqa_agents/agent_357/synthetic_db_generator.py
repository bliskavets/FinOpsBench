import argparse
import sqlite3
import os

# -----------------------------------------------------------------------------
# Synthetic database generator for the Troubled Debt Restructurings scenario.
# -----------------------------------------------------------------------------
# This script creates a tiny SQLite database that captures the information
# required to answer the question:
#     "What was the change in the balance in millions of non-performing loans
#      from 2012 to 2013?"
#
# Schema (very small on purpose):
#     tdr_summary (
#         id          INTEGER  PRIMARY KEY AUTOINCREMENT,
#         category    TEXT     NOT NULL,   -- e.g. 'nonperforming'
#         year        INTEGER  NOT NULL,   -- e.g. 2013
#         amount_mn   REAL     NOT NULL    -- amount in millions
#     )
#
# For realism and to allow future multi-hop reasoning, rows for several
# categories are inserted although only the "nonperforming" rows are actually
# needed to compute the desired answer.
# -----------------------------------------------------------------------------

def build_database(db_path: str):
    # Remove existing database if it exists so the script is idempotent.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema.
    cur.execute(
        """
        CREATE TABLE tdr_summary (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount_mn REAL NOT NULL
        );
        """
    )

    # Data mirroring the values found in the 10-K excerpt (amounts in millions).
    data_rows = [
        # 2013
        ("total consumer lending", 2013, 2161),
        ("total commercial lending", 2013, 578),
        ("total tdrs", 2013, 2739),
        ("nonperforming", 2013, 1511),
        ("accruing", 2013, 1062),
        ("credit card", 2013, 166),
        # 2012
        ("total consumer lending", 2012, 2318),
        ("total commercial lending", 2012, 541),
        ("total tdrs", 2012, 2859),
        ("nonperforming", 2012, 1589),
        ("accruing", 2012, 1037),
        ("credit card", 2012, 233),
    ]

    cur.executemany(
        "INSERT INTO tdr_summary (category, year, amount_mn) VALUES (?, ?, ?);",
        data_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite database for finance scenario")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be created (default: synthetic_finance.db)",
    )

    args = parser.parse_args()
    build_database(args.output)


if __name__ == "__main__":
    main()