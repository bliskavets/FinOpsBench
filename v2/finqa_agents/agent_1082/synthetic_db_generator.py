import argparse
import sqlite3
import os

"""
Synthetic DB Generator (initial version)
---------------------------------------
This script creates a very small SQLite database that is *just sufficient* to
answer the question: "What is the growth rate in net revenue from 2009 to
2010?"

Schema
======
1. net_revenue
   - year INTEGER PRIMARY KEY
   - amount REAL               -- value in millions of dollars

Only the rows strictly needed to compute the growth rate (2009 and 2010) are
inserted at this stage.
"""

def create_connection(path: str):
    # ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    return sqlite3.connect(path)

def init_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS net_revenue (
            year INTEGER PRIMARY KEY,
            amount REAL NOT NULL -- stored in millions of dollars
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Insert the two rows we care about."""
    data = [
        (2009, 485.1),
        (2010, 540.2),
    ]
    cur = conn.cursor()
    cur.executemany("INSERT OR REPLACE INTO net_revenue(year, amount) VALUES (?, ?);", data)
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic_finance.db for the net revenue growth question.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite DB file to create.")
    args = parser.parse_args()

    conn = create_connection(args.output)
    init_schema(conn)
    seed_data(conn)
    conn.close()

if __name__ == "__main__":
    main()
