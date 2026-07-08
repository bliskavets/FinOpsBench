import argparse
import sqlite3

# Synthetic Database Generator for the finance scenario
# -----------------------------------------------------
# This script creates a very small SQLite database that contains exactly the
# information needed to answer the question:
#   "what was the average dividend or cash dividends received from consolidated
#    subsidiaries and from affiliates accounted for by the equity method in
#    millions in 2002?"
#
# According to the original table, the numbers for 2002 are:
#     subsidiaries – 771 (in millions)
#     affiliates   –  44 (in millions)
#
# We store these values in a single table called `cash_dividends` with the
# following schema:
#     id          INTEGER PRIMARY KEY AUTOINCREMENT
#     year        INTEGER
#     source      TEXT        -- 'subsidiaries' or 'affiliates'
#     amount      REAL        -- value in millions
#
# For completeness we also insert the 2001 and 2003 rows from the table so that
# the database looks a bit more realistic, but the 2002 rows are the only ones
# strictly necessary to compute the required ratio (or, as it is misleadingly
# called in the question, the “average”).


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cash_dividends (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            source TEXT NOT NULL,
            amount REAL NOT NULL
        );
        """
    )
    conn.commit()


def insert_data(conn: sqlite3.Connection):
    """Insert the hard-coded synthetic data covering years 2001-2003."""
    data = [
        # year, source, amount (in millions)
        (2003, "subsidiaries", 807),
        (2003, "affiliates",      43),

        (2002, "subsidiaries", 771),
        (2002, "affiliates",      44),

        (2001, "subsidiaries", 1038),
        (2001, "affiliates",       21),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO cash_dividends (year, source, amount) VALUES (?, ?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to create.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        insert_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
