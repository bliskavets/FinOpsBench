import argparse
import sqlite3
import os

"""
This script creates a minimal synthetic SQLite database that is JUST sufficient
for answering the sample question:
    "What was the percentage change in net cash provided by operating activities between 2012 and 2013?"

Database name (path) is supplied via --output argument and defaults to
    synthetic_finance.db

Schema:
    CREATE TABLE cash_flow (
        year INTEGER,
        metric TEXT,
        amount INTEGER,  -- stored in millions, same units as scenario
        PRIMARY KEY (year, metric)
    );

Data inserted (all in millions):
    2012  | net cash provided by operating activities | 18884
    2013  | net cash provided by operating activities | 20776

Additional metrics / years will be added in the augmented generator.
"""

def create_db(path: str):
    # Remove existing file (to allow regeneration without errors)
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE cash_flow (
            year INTEGER,
            metric TEXT,
            amount INTEGER,
            PRIMARY KEY (year, metric)
        );
        """
    )

    # Insert the minimal rows required
    data = [
        (2012, 'net cash provided by operating activities', 18884),
        (2013, 'net cash provided by operating activities', 20776),
    ]

    cur.executemany(
        "INSERT INTO cash_flow (year, metric, amount) VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', default='synthetic_finance.db', help='Path to output SQLite database')
    args = parser.parse_args()

    create_db(args.output)


if __name__ == '__main__':
    main()
