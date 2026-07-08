import argparse
import sqlite3
import os

"""
Synthetic DB Generator for HR Solutions Financial Scenario
--------------------------------------------------------
This script creates a lightweight SQLite database that      
contains just enough information to answer the question:
"What was the percentage change in the revenues from 2009 to 2010?"

Schema
------
1. table: revenue_history
   columns:
       year INTEGER PRIMARY KEY,   -- e.g. 2008, 2009, 2010
       revenue REAL                -- revenue amount in the scenario’s units

Only the years present in the original snippet are stored.  
Additional years / tables will be added later in the *augmented* version.
"""

def build_database(db_path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS revenue_history (
            year INTEGER PRIMARY KEY,
            revenue REAL
        );
        """
    )

    # Insert the three years we know about
    data = [
        (2008, 1356.0),
        (2009, 1267.0),
        (2010, 2111.0),
    ]
    cur.executemany("INSERT OR REPLACE INTO revenue_history (year, revenue) VALUES (?, ?);", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for HR Solutions scenario")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()