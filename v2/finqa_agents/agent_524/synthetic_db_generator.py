import argparse
import sqlite3
import os

"""
This script builds a minimal SQLite database that contains
just enough information to answer the question:
    "What is the anticipated increase to the global cruise fleet berths from 2014-2018?"

Schema
------
1. fleet_stats
   - year_end               INTEGER PRIMARY KEY
   - total_berths           INTEGER         -- total berths in the global fleet at the end of the year

2. future_capacity_additions
   - id                     INTEGER PRIMARY KEY AUTOINCREMENT
   - period_start           INTEGER         -- first year of the period (inclusive)
   - period_end             INTEGER         -- last year of the period (inclusive)
   - ships_expected         INTEGER         -- number of ships expected to be placed in service
   - additional_berths      INTEGER         -- aggregate berths expected to be added in the period

Only the rows needed for the computation are inserted.
"""

def build_database(db_path: str):
    # Remove old db if it exists to avoid stale data when re-running
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create tables
    cur.execute(
        """
        CREATE TABLE fleet_stats (
            year_end INTEGER PRIMARY KEY,
            total_berths INTEGER NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE future_capacity_additions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            period_start INTEGER NOT NULL,
            period_end INTEGER NOT NULL,
            ships_expected INTEGER NOT NULL,
            additional_berths INTEGER NOT NULL
        );
        """
    )

    # Insert the single row we need: total berths at end of 2013
    cur.execute(
        "INSERT INTO fleet_stats (year_end, total_berths) VALUES (? , ?);",
        (2013, 436_000),
    )

    # Insert future capacity additions for 2014-2018
    cur.execute(
        """
        INSERT INTO future_capacity_additions (
            period_start,
            period_end,
            ships_expected,
            additional_berths
        ) VALUES (?,?,?,?);
        """,
        (2014, 2018, 26, 71_000),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where SQLite DB will be saved")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
