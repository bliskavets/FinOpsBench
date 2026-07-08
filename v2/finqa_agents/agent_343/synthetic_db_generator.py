import argparse
import sqlite3

"""
This script creates a synthetic SQLite database that stores the Black-Scholes model
assumptions for three fiscal years (2007-2009) for Abiomed’s ESPP valuation.
Only the data that is **required** to answer the question (the expected volatility
figures) is inserted, but the table is generic enough to hold other parameters
so that it can be naturally extended in later, more complex steps.

Schema
------
Table: black_scholes_assumptions
    year        INTEGER  -- e.g., 2009
    parameter   TEXT     -- e.g., "expected volatility"
    value       REAL     -- numeric value (percentage as a float, e.g., 67.2)
Primary key is the combination (year, parameter).
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS black_scholes_assumptions (
            year INTEGER NOT NULL,
            parameter TEXT NOT NULL,
            value REAL NOT NULL,
            PRIMARY KEY (year, parameter)
        );
        """
    )
    conn.commit()


def insert_sample_data(conn: sqlite3.Connection):
    data = [
        # Expected volatility values extracted from the scenario description.
        (2009, "expected volatility", 67.2),
        (2008, "expected volatility", 45.2),
        (2007, "expected volatility", 39.8),
        # We also add some additional, non-essential parameters for realism.
        (2009, "risk-free interest rate", 1.01),
        (2008, "risk-free interest rate", 4.61),
        (2007, "risk-free interest rate", 4.84),
        (2009, "expected life (years)", 0.5),
        (2008, "expected life (years)", 0.5),
        (2007, "expected life (years)", 0.5),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO black_scholes_assumptions (year, parameter, value) VALUES (?, ?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        insert_sample_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()