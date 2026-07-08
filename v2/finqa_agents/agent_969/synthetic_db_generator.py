import argparse
import sqlite3
import os

"""
This script creates a **minimal** synthetic SQLite database that is sufficient
for answering the question:
    "what was the percent of the proved undeveloped reserves in u.s . onshore as of december 31 2010 in north america"

Schema (very small on purpose for the **initial** environment):
    proved_undeveloped_reserves
        region          TEXT    -- e.g. "US Onshore", "Canada", "North America"
        year            INTEGER -- calendar year of the data (e.g. 2010, 2011)
        volume_m mboe  REAL    -- proved undeveloped reserves volume in MMboe

Only the rows actually required to compute the requested percentage are
inserted, plus a couple of obvious distractors that are *not* needed but keep
the schema realistic.
"""

def build_database(db_path: str):
    if os.path.exists(db_path):
        os.remove(db_path)  # make the script idempotent

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE proved_undeveloped_reserves (
            region TEXT NOT NULL,
            year   INTEGER NOT NULL,
            volume_mmboe REAL NOT NULL,
            PRIMARY KEY (region, year)
        )
        """
    )

    # Data required for the question (year 2010)
    data_2010 = [
        ("US Onshore", 2010, 411.0),
        ("Canada", 2010, 420.0),
        ("North America", 2010, 831.0),
    ]

    # Extra rows for 2011 to avoid trivial single-row filtering
    data_2011 = [
        ("US Onshore", 2011, 403.0),
        ("Canada", 2011, 379.0),
        ("North America", 2011, 782.0),
    ]

    cur.executemany(
        "INSERT INTO proved_undeveloped_reserves (region, year, volume_mmboe) VALUES (?,?,?)",
        data_2010 + data_2011,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database for PUD reserves scenario")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()