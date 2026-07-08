import argparse
import sqlite3
import os

"""
synthetic_db_generator.py
------------------------
Creates a minimal SQLite database that contains exactly the information
required to answer the question:
    "What is the growth rate in the balance of cash, cash equivalents and
     marketable securities from 2012 to 2013?"

Schema (minimal version):
    balance_sheet ( 
        year INTEGER,               -- reporting year (e.g. 2012, 2013)
        item TEXT,                  -- balance-sheet line item
        amount REAL,                -- amount in millions of USD
        PRIMARY KEY (year, item)
    )

Only the two required records are inserted.  All further complexity will be
added later in the augmented generator.
"""

def create_connection(db_path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    return sqlite3.connect(db_path)

def init_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS balance_sheet;")
    cur.execute(
        """
        CREATE TABLE balance_sheet (
            year INTEGER,
            item TEXT,
            amount REAL,
            PRIMARY KEY (year, item)
        );
        """
    )
    conn.commit()

def populate_data(conn: sqlite3.Connection):
    # Only the necessary entries to answer the question
    data = [
        (2013, "cash_cash_equivalents_and_marketable_securities", 1642.1),
        (2012, "cash_cash_equivalents_and_marketable_securities", 2590.8),
    ]
    conn.executemany(
        "INSERT INTO balance_sheet (year, item, amount) VALUES (?, ?, ?);",
        data,
    )
    conn.commit()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        init_schema(conn)
        populate_data(conn)
    finally:
        conn.close()

if __name__ == "__main__":
    main()
