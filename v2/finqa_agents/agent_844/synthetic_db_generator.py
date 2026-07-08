import argparse
import sqlite3
import os

"""
This script creates a very small SQLite database that contains only the
information necessary to answer the following question:

    "What was the average percent of trading through telecommunication hubs for 2008-2010?"

We store the yearly percentage of total trading volume that was executed
"through telecommunication hubs" for the years 2008, 2009, and 2010.  The
agent and the tools built on top of this DB can later calculate the required
average.

Schema (minimal):

1. hub_trading_percentage
   ---------------------------------------------
   | year INTEGER PRIMARY KEY | pct REAL |
   ---------------------------------------------
   Stores one row per year with the percentage value already expressed as a
   numeric value (e.g., 8 for 8%).

Only the rows relevant to the time window (2008‒2010) are inserted so that
there is exactly the information required and nothing more at this stage.
"""

def build_database(db_path: str):
    # Remove existing DB if present to make the script idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE hub_trading_percentage (
            year INTEGER PRIMARY KEY,
            pct REAL NOT NULL
        );
        """
    )

    # Insert the synthetic rows corresponding to 2008, 2009, 2010
    data = [
        (2008, 8.0),
        (2009, 7.0),
        (2010, 8.0),
    ]
    cur.executemany("INSERT INTO hub_trading_percentage (year, pct) VALUES (?, ?);", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the CME scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be stored.")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
