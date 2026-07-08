import argparse
import sqlite3

# --------------------------------------------------------------------------------------
# Synthetic Database Generator for the financial scenario.
# --------------------------------------------------------------------------------------
# This script builds a minimal SQLite database that contains exactly the information
# required to answer the question:
#     "What was the percent of the decline in the account balance in the allowance for
#      doubtful accounts from 2016 to 2017?"
#
# The schema is intentionally simple at this stage and will be augmented later. For now,
# we only capture the beginning-of-year balances for the allowance for doubtful accounts.
# --------------------------------------------------------------------------------------

def build_db(conn: sqlite3.Connection):
    cur = conn.cursor()

    # 1. Create the core table holding allowance information
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS allowance_doubtful_accounts (
            year INTEGER PRIMARY KEY,
            balance_beginning REAL NOT NULL,
            balance_end REAL
        );
        """
    )

    # 2. Populate the table with the three years of data given in the scenario
    data = [
        (2015, 38.9, 46.7),   # (year, beg. bal., end bal.)
        (2016, 46.7, 44.0),
        (2017, 44.0, 38.9),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO allowance_doubtful_accounts (year, balance_beginning, balance_end) VALUES (?, ?, ?);",
        data,
    )

    # 3. A small auxiliary table (not strictly necessary yet) to make later
    #    extensions easier
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metadata (
            key TEXT PRIMARY KEY,
            value TEXT
        );
        """
    )
    cur.execute(
        "INSERT OR REPLACE INTO metadata (key, value) VALUES ('source', 'synthetic generator v1');"
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic SQLite finance DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the DB should be saved.")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        build_db(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()