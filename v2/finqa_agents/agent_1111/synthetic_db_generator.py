import argparse
import sqlite3

"""
This script creates a very small synthetic finance database that is **just sufficient**
for answering the question:
    "What is the growth rate of revenue from 2013 to 2014?"

Schema (so far):
    financials
        year   INTEGER  – fiscal year (e.g. 2014)
        metric TEXT     – name of the metric (e.g. 'revenue')
        amount REAL     – value expressed in millions USD

Only the rows that are strictly required for the computation are inserted, but more
rows could be added later (in the augmented version).
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financials (
            year   INTEGER NOT NULL,
            metric TEXT    NOT NULL,
            amount REAL    NOT NULL,
            PRIMARY KEY (year, metric)
        );
        """
    )
    conn.commit()


def populate_seed_data(conn: sqlite3.Connection):
    data = [
        # Only the values that are essential for the question.
        (2014, "revenue", 7834.0),
        (2013, "revenue", 7789.0),
        # A bit of extra context – not required but realistic.
        (2012, "revenue", 7632.0),
        (2014, "operating_income", 1648.0),
        (2013, "operating_income", 1540.0),
    ]
    cur = conn.cursor()
    cur.executemany("INSERT OR REPLACE INTO financials VALUES (?, ?, ?);", data)
    conn.commit()


def main(output_path: str):
    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        populate_seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be stored.")
    args = parser.parse_args()
    main(args.output)
