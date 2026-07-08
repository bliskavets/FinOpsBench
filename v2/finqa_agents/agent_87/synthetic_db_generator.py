import argparse
import sqlite3
import os

"""
This script generates a synthetic SQLite database with just enough financial
information to answer the question:
    "What is the net change in net revenue during 2015?"

Schema (minimal version):
-------------------------------------------------------------------
Table: financial_metrics
    id      INTEGER PRIMARY KEY
    year    INTEGER              -- e.g. 2014, 2015
    metric  TEXT                 -- e.g. 'net revenue'
    amount  INTEGER              -- amount in millions USD
-------------------------------------------------------------------
Only the rows strictly necessary for the answer are inserted:
    (2014, 'net revenue', 2224)
    (2015, 'net revenue', 1666)

The net change can then be obtained with a simple SQL query such as:
    SELECT (SELECT amount FROM financial_metrics WHERE year=2015 AND metric='net revenue') -
           (SELECT amount FROM financial_metrics WHERE year=2014 AND metric='net revenue');
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    # Remove existing db if present to ensure idempotency during regeneration.
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    # Create table.
    cur.execute(
        """
        CREATE TABLE financial_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            amount INTEGER NOT NULL -- stored in millions USD
        );
        """
    )

    # Insert the two critical rows.
    data_rows = [
        (2014, "net revenue", 2224),
        (2015, "net revenue", 1666),
    ]
    cur.executemany(
        "INSERT INTO financial_metrics (year, metric, amount) VALUES (?, ?, ?);",
        data_rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()