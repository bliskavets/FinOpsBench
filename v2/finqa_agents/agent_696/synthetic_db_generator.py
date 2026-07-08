import argparse
import sqlite3
import os

"""
Synthetic DB Generator (basic version)
This script creates a small SQLite database that contains just enough
information to answer the question:
    "What is the net change in net revenue during 2016 for Entergy New Orleans, Inc?"

Schema (very small):
--------------------------------------------------
financials
    company          TEXT
    year             INTEGER
    metric           TEXT          -- e.g. 'net_revenue'
    value_millions   REAL          -- stored in millions USD

We insert rows for 2015 and 2016 net revenue for the company plus a few
irrelevant rows (to be expanded in augmented version).
"""

def build_database(path: str):
    # Ensure parent directory exists
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    # Remove existing db if present so script is idempotent
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE financials (
            company TEXT NOT NULL,
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            value_millions REAL NOT NULL,
            PRIMARY KEY (company, year, metric)
        );
        """
    )

    # Insert the key rows needed for the answer
    data = [
        ("Entergy New Orleans, Inc.", 2015, "net_revenue", 293.9),
        ("Entergy New Orleans, Inc.", 2016, "net_revenue", 317.2),

        # A couple of extra rows that are *not* required for the solution but
        # make the table look slightly more realistic.
        ("Entergy New Orleans, Inc.", 2015, "operating_income", 120.4),
        ("Entergy New Orleans, Inc.", 2016, "operating_income", 128.7),
        ("Some Other Utility Co.", 2015, "net_revenue", 500.1),
        ("Some Other Utility Co.", 2016, "net_revenue", 512.9),
    ]

    cur.executemany(
        "INSERT INTO financials (company, year, metric, value_millions) VALUES (?, ?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written.")
    args = parser.parse_args()

    build_database(args.output)

if __name__ == "__main__":
    main()
