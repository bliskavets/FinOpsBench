import argparse
import sqlite3
import os

"""
synthetic_db_generator.py

Creates a small SQLite database that stores the option–pricing assumption
metrics (including dividend yield) for the years 2008–2010.  Only the
information needed to ultimately answer the task-question is modelled, while
still leaving room for future expansion / augmentation.

Schema
------
assumptions
    year INTEGER
    metric TEXT      -- e.g. "risk_free_interest_rate", "dividend_yield"
    value REAL       -- value stored as a number (percentage points, not in %)

PRIMARY KEY (year, metric)
"""

def make_connection(path: str):
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    return sqlite3.connect(path)

def initialise_schema(con: sqlite3.Connection):
    cur = con.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS assumptions (
            year   INTEGER NOT NULL,
            metric TEXT    NOT NULL,
            value  REAL    NOT NULL,
            PRIMARY KEY (year, metric)
        );
        """
    )
    con.commit()

def populate_data(con: sqlite3.Connection):
    cur = con.cursor()

    # Data derived from the scenario description
    raw_data = {
        2010: {
            "risk_free_interest_rate": 1.1,
            "volatility": 35.6,
            "dividend_yield": 0.7,
            "weighted_average_expected_life": 4.4,
        },
        2009: {
            "risk_free_interest_rate": 2.3,
            "volatility": 35.0,
            "dividend_yield": 1.0,
            "weighted_average_expected_life": 5.0,
        },
        2008: {
            "risk_free_interest_rate": 2.8,
            "volatility": 26.0,
            "dividend_yield": 1.0,
            "weighted_average_expected_life": 5.3,
        },
    }

    rows = [
        (year, metric, value)
        for year, metrics in raw_data.items()
        for metric, value in metrics.items()
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO assumptions (year, metric, value) VALUES (?,?,?);",
        rows,
    )
    con.commit()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path to the SQLite DB file to create"
    )
    args = parser.parse_args()

    # Build DB
    con = make_connection(args.output)
    try:
        initialise_schema(con)
        populate_data(con)
    finally:
        con.close()

if __name__ == "__main__":
    main()
