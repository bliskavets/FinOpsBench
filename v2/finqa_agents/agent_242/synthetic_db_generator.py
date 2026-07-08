import argparse
import sqlite3

"""
This script generates a minimal SQLite database that contains the data
necessary to answer the question:
    "what was the allowance for borrowed funds used during construction as a
     percentage of allowance for other funds used during construction during
     2015?"

The required data are the yearly amounts (2013-2015) for two categories of
AFUDC allowances:
  * allowance for other funds used during construction  (category = 'other')
  * allowance for borrowed funds used during construction (category = 'borrowed')

Those six data points are stored in a single table named `afudc_allowances`.
Each row represents one (year, category) pair.
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    # Connect to (or create) the SQLite database file
    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS afudc_allowances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,
            category TEXT NOT NULL,           -- 'borrowed' or 'other'
            amount REAL NOT NULL              -- In millions of dollars
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate with synthetic data (directly taken from the scenario table)
    # ------------------------------------------------------------------
    data = [
        (2015, "other", 13),
        (2015, "borrowed", 8),
        (2014, "other", 9),
        (2014, "borrowed", 6),
        (2013, "other", 13),
        (2013, "borrowed", 6),
    ]

    cur.executemany(
        "INSERT INTO afudc_allowances (fiscal_year, category, amount) VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()