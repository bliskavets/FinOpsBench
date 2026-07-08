import argparse
import sqlite3
from pathlib import Path

# ----------------------------------------------------------------------------
# Synthetic Database Generator for Teleflex ROI Scenario
# ----------------------------------------------------------------------------
# This script creates a **minimal** SQLite database that contains exactly the
# information needed to answer the question:
#   "What is the ROI of an investment in Teleflex Incorporated from 2013 to 2014?"
#
# Database: synthetic_finance.db  (or whatever path is provided via --output)
# Tables:
#   1. stock_performance
#        - company TEXT  (lower-case for easier matching)
#        - year    INTEGER
#        - index_value REAL  (cumulative value, base 100 @ 2013)
#
# The script inserts the five-year cumulative values for three rows present in
# the source markdown table.  You are free to add more rows or columns later
# during the *augmented* phase, but for the initial environment this suffices.
# ----------------------------------------------------------------------------

def build_database(db_path: Path):
    """Create the SQLite database and populate it with synthetic data."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it exists so the generator is idempotent.
    cur.execute("DROP TABLE IF EXISTS stock_performance")

    cur.execute(
        """
        CREATE TABLE stock_performance (
            company TEXT NOT NULL,
            year INTEGER NOT NULL,
            index_value REAL NOT NULL,
            PRIMARY KEY (company, year)
        );
        """
    )

    # Data taken from the provided markdown table.
    data = {
        "teleflex incorporated": {
            2013: 100,
            2014: 124,
            2015: 143,
            2016: 177,
            2017: 275,
            2018: 288,
        },
        "s&p 500 index": {
            2013: 100,
            2014: 114,
            2015: 115,
            2016: 129,
            2017: 157,
            2018: 150,
        },
        "s&p 500 healthcare equipment & supply index": {
            2013: 100,
            2014: 126,
            2015: 134,
            2016: 142,
            2017: 186,
            2018: 213,
        },
    }

    # Insert rows.
    rows = [
        (company, year, value)
        for company, yearly in data.items()
        for year, value in yearly.items()
    ]

    cur.executemany(
        "INSERT INTO stock_performance (company, year, index_value) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to sqlite db file.")
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists (helpful for CI paths).
    db_path.parent.mkdir(parents=True, exist_ok=True)

    build_database(db_path)

    print(f"Synthetic database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
