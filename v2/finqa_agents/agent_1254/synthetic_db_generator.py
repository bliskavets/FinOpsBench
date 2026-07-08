import argparse
import sqlite3
import os

"""
synthetic_db_generator.py
------------------------
This script generates a *minimal* Sqlite database that contains the data points
needed to compute the answer to the question:
    "What was the percentage change in the expected volatility from 2012 to 2013?"

Schema (v1):
    option_assumptions
        year                INTEGER  -- fiscal year the assumption relates to
        assumption_name     TEXT     -- e.g. "expected_volatility", "risk_free_rate", etc.
        value               REAL     -- numeric value (stored as percentage, e.g. 27.8 for 27.8%)
        PRIMARY KEY (year, assumption_name)

Only three rows are strictly required, but we also add a couple of additional
rows (other assumptions) so that future tools can retrieve them if necessary.
"""

EXAMPLE_DATA = [
    # expected volatilities – the key data for the question
    (2012, "expected_volatility", 27.8),
    (2013, "expected_volatility", 28.9),
    (2014, "expected_volatility", 27.5),

    # some other assumptions from the disclosure (not needed for the answer but
    # realistic and handy for potential future questions/tools)
    (2012, "risk_free_rate", 0.8),
    (2013, "risk_free_rate", 0.7),
    (2014, "risk_free_rate", 1.4),
    (2012, "dividend_yield", 3.2),
    (2013, "dividend_yield", 3.2),
    (2014, "dividend_yield", 3.2),
]

def generate_database(db_path: str):
    # Remove any existing file to start from a clean slate (idempotent generator)
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE option_assumptions (
            year INTEGER NOT NULL,
            assumption_name TEXT NOT NULL,
            value REAL NOT NULL,
            PRIMARY KEY (year, assumption_name)
        );
        """
    )

    # Populate with the example data
    cur.executemany(
        "INSERT INTO option_assumptions (year, assumption_name, value) VALUES (?, ?, ?);",
        EXAMPLE_DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be written.",
    )
    args = parser.parse_args()

    generate_database(args.output)


if __name__ == "__main__":
    main()
