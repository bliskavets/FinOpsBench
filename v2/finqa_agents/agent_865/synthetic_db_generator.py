import argparse
import sqlite3
from datetime import date

# ---------------------------------------------------------------------------
# Synthetic Finance DB generator (minimal version for the basic environment)
# ---------------------------------------------------------------------------
# This script generates a tiny SQLite database that contains just enough
# information to answer the question:
#   "By how much did American Airlines Group Inc. common stock out-perform the
#    S&P 500 index over the 4-year period?"
#
# To keep things minimal yet realistic, the database consists of one table
# (stock_performance) holding the cumulative-return index values presented in
# the disclosure.  Each record stores the entity name, the observation date and
# the cumulative-return value (base = 100 on 12/9/2013).
#
# The important numbers for the question are the 12/31/2015 values:
#     American Airlines Group Inc.  -> 175
#     AMEX Airline Index           -> 127  (used as benchmark in supplied key)
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS stock_performance (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            entity      TEXT NOT NULL,           -- company or index name
            obs_date    TEXT NOT NULL,           -- ISO date string YYYY-MM-DD
            value       REAL NOT NULL           -- cumulative return index
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the four observation dates for all three entities."""
    data = [
        # entity,                 obs_date,      value
        ("American Airlines Group Inc.", "2013-12-09", 100),
        ("American Airlines Group Inc.", "2013-12-31", 103),
        ("American Airlines Group Inc.", "2014-12-31", 219),
        ("American Airlines Group Inc.", "2015-12-31", 175),

        ("AMEX Airline Index",            "2013-12-09", 100),
        ("AMEX Airline Index",            "2013-12-31", 102),
        ("AMEX Airline Index",            "2014-12-31", 152),
        ("AMEX Airline Index",            "2015-12-31", 127),

        ("S&P 500",                       "2013-12-09", 100),
        ("S&P 500",                       "2013-12-31", 102),
        ("S&P 500",                       "2014-12-31", 114),
        ("S&P 500",                       "2015-12-31", 113),
    ]

    cur = conn.cursor()
    cur.executemany(
        """INSERT INTO stock_performance (entity, obs_date, value)
               VALUES (?, ?, ?);""",
        data,
    )
    conn.commit()


def main(db_path: str):
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Target SQLite DB path.")
    args = parser.parse_args()
    main(args.output)
