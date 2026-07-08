import argparse
import sqlite3

"""
This script creates a minimal SQLite database that contains the data
necessary to answer the question:
"What is the increase in the deductions during 2006 and 2007, in thousands of dollars?"

The database consists of a single table:
    accumulated_depreciation (
        year INTEGER,         -- calendar year
        category TEXT,        -- either 'additions' or 'deductions'
        amount_thousands INTEGER  -- amount in thousands of dollars (absolute value)
    )
Only the rows relevant to the calculation are inserted, keeping this first
version of the environment simple.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS accumulated_depreciation (
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            amount_thousands INTEGER NOT NULL,
            PRIMARY KEY (year, category)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    # Data extracted from the scenario table (already converted to absolute values)
    rows = [
        (2005, "deductions", 15244),
        (2006, "deductions", 12807),
        (2007, "deductions", 80258),
        # You could add the corresponding additions rows as well, but they are
        # not required for answering the target question at this stage.
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO accumulated_depreciation (year, category, amount_thousands) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


def main(output_path: str):
    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite DB to create")
    args = parser.parse_args()
    main(args.output)
