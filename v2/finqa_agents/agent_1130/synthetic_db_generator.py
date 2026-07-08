import argparse
import sqlite3

"""
synthetic_db_generator.py
------------------------
This script builds a very small SQLite database that contains the option–pricing
assumptions for the three years that are relevant for the question (2007-2009).
Only the columns that might reasonably appear in the real financial note are
included, but the only column strictly necessary to solve the current task is
`risk_free_rate`.

The database structure is intentionally simple at this stage (it will be
augmented later on):

Table: assumptions
    year                     INTEGER PRIMARY KEY
    risk_free_rate           REAL      -- stored as the plain percent value (e.g. 2.5 for 2.5 %)
    expected_term_years      REAL
    expected_volatility      REAL
    expected_dividend_yield  REAL
    wavg_fair_value          REAL
"""

def build_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS assumptions (
            year INTEGER PRIMARY KEY,
            risk_free_rate REAL,
            expected_term_years REAL,
            expected_volatility REAL,
            expected_dividend_yield REAL,
            wavg_fair_value REAL
        );
        """
    )

    # Remove any pre-existing rows to make the generator idempotent
    cur.execute("DELETE FROM assumptions;")

    # Insert rows for 2007-2009 – numbers taken from the scenario table
    rows = [
        (2007, 4.4, 6.25, 30.9, 0.6, 41.03),
        (2008, 3.2, 6.25, 37.9, 0.3, 78.54),
        (2009, 2.5, 6.17, 41.7, 0.4, 71.03),
    ]
    cur.executemany(
        "INSERT INTO assumptions (year, risk_free_rate, expected_term_years, expected_volatility, expected_dividend_yield, wavg_fair_value) VALUES (?, ?, ?, ?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()