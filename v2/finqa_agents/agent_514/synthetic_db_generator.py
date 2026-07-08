import argparse
import sqlite3
import os

"""
Synthetic DB Generator (basic version)
--------------------------------------
Creates a minimal SQLite database that contains exactly the facts that are
required to answer the question:

1. Total proved-undeveloped reserves at year-end 2015 ("pud_reserves" table).
2. What percentage those reserves represent of the company’s total proved
   reserves ("pud_percentage" table).

With these two values an agent (or the reference `correct_plan.py`) can
compute the total proved reserves for year-end 2015 via:
   total_proved = pud_total / (percentage / 100).

The script purposefully keeps the schema very small – the complexity will be
introduced later in the *augmented* version.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Table with proved-undeveloped reserves split by region as in the excerpt
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS pud_reserves (
            year INTEGER,
            region TEXT,
            volume_mmboe REAL,
            PRIMARY KEY (year, region)
        )
        """
    )

    # Table that stores what percent of total proved reserves the PUD balance
    # represents for each year.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS pud_percentage (
            year INTEGER PRIMARY KEY,
            percentage REAL -- stored as 17 for 17%
        )
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert PUD reserves for two years to look realistic (only 2015 is needed)
    pud_rows = [
        # year, region, volume_mmboe
        (2014, "US", 305.0),
        (2014, "Canada", 384.0),
        (2014, "Total", 689.0),
        (2015, "US", 75.0),
        (2015, "Canada", 301.0),
        (2015, "Total", 376.0),
    ]
    cur.executemany("INSERT OR REPLACE INTO pud_reserves VALUES (?,?,?)", pud_rows)

    # Insert the percentage value mentioned in the narrative
    pct_rows = [
        (2015, 17.0),  # 17% at year-end 2015
    ]
    cur.executemany("INSERT OR REPLACE INTO pud_percentage VALUES (?,?)", pct_rows)

    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the output SQLite database file")
    args = parser.parse_args()

    # Remove existing file to start fresh
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()