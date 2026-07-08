import argparse
import sqlite3
from datetime import datetime

"""
Synthetic Database Generator
---------------------------
This script builds a *very small* SQLite database that represents a subset of
Intel’s accumulated other comprehensive income (AOCI) disclosure that is needed
for the question:
    "What is the net change in accumulated other comprehensive income during 2015?"

The net change can be found by subtracting the AOCI balance at the beginning of
2015 (i.e. 27-Dec-2014) from the AOCI balance at the end of 2015 (i.e.
26-Dec-2015).  Therefore the database only needs to contain the total AOCI
balances for these two dates.

For completeness (and to already hint towards the forthcoming *augmented*
version) we also add one distractor record for 2016, but an agent will not need
it to answer the 2015 question.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # AOCI total balance by reporting date
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS aoci_totals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_date TEXT NOT NULL,   -- ISO date string YYYY-MM-DD
            total INTEGER NOT NULL       -- Balance in millions of USD
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the minimal set of rows needed for the task."""
    cur = conn.cursor()

    data = [
        # (report_date, total_in_millions)
        ("2014-12-27", 666),  # December 27, 2014
        ("2015-12-26", 60),   # December 26, 2015
        ("2016-12-31", 106),  # December 31, 2016 – distractor, not required
    ]

    cur.executemany(
        "INSERT INTO aoci_totals (report_date, total) VALUES (?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    # Create (or overwrite) the SQLite database
    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()

    print(f"Synthetic database generated at {args.output}")


if __name__ == "__main__":
    main()
