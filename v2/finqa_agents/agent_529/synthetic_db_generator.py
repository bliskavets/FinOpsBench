import argparse
import sqlite3

# Synthetic database generator for the financial scenario
# -------------------------------------------------------
# This script builds a very small SQLite database that contains exactly the
# information required to compute the ratio of the growth of Citi’s cumulative
# total return to that of the S&P 500 for the year 2013 (relative to the
# 2010 baseline).  
# The database intentionally contains only the minimal schema and rows needed
# at this stage of the environment building process.  More distracting tables
# and rows will be added in the "augmented" version later.
# -------------------------------------------------------


DATA_ROWS = [
    ("31-dec-2010", 100.00, 100.00, 100.00),
    ("30-dec-2011", 55.67, 102.11, 82.94),
    ("31-dec-2012", 83.81, 118.45, 106.84),
    ("31-dec-2013", 110.49, 156.82, 144.90),
    ("31-dec-2014", 114.83, 178.28, 166.93),
    ("31-dec-2015", 110.14, 180.75, 164.39),
]


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS cumulative_returns (
    date TEXT PRIMARY KEY,
    citi REAL NOT NULL,
    sp500 REAL NOT NULL,
    sp_financials REAL NOT NULL
);
"""

INSERT_SQL = """
INSERT OR REPLACE INTO cumulative_returns (date, citi, sp500, sp_financials)
VALUES (?, ?, ?, ?);
"""


def build_db(db_path: str):
    """Create the SQLite database and populate it with synthetic data."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.executescript(SCHEMA_SQL)

    # Populate rows
    cur.executemany(INSERT_SQL, DATA_ROWS)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved",
    )
    args = parser.parse_args()

    build_db(args.output)
