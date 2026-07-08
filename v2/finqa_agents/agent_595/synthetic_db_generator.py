import argparse
import sqlite3

# --------------------------------------------------------------------------------------
# Synthetic DB Generator (Step 2)
# --------------------------------------------------------------------------------------
# This script builds a minimal SQLite database that contains just enough information
# to calculate the percentage of current (year-2013) exposure for each type of
# commercial commitment.  Only one table – commitments – is required at this stage.
# --------------------------------------------------------------------------------------

RAW_DATA = [
    # commitment_type                total  y2013  y2014  y2015  y2016  y2017  after_2017
    (
        "credit facilities",
        1800,
        0,
        0,
        1800,
        0,
        0,
        0,
    ),
    (
        "receivables securitization facility",
        600,
        600,
        0,
        0,
        0,
        0,
        0,
    ),
    (
        "guarantees",
        307,
        8,
        214,
        12,
        30,
        10,
        33,
    ),
    (
        "standby letters of credit",
        25,
        24,
        1,
        0,
        0,
        0,
        0,
    ),
    (
        "total commercial commitments",
        2732,
        632,
        215,
        1812,
        30,
        10,
        33,
    ),
]


def build_database(path: str):
    """Create the SQLite DB and populate it with the commitments table."""
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop table if it exists to keep script idempotent
    cur.execute("DROP TABLE IF EXISTS commitments")

    cur.execute(
        """
        CREATE TABLE commitments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            commitment_type TEXT UNIQUE,
            total REAL,
            y2013 REAL,
            y2014 REAL,
            y2015 REAL,
            y2016 REAL,
            y2017 REAL,
            after_2017 REAL
        )
        """
    )

    cur.executemany(
        """
        INSERT INTO commitments (
            commitment_type, total, y2013, y2014, y2015, y2016, y2017, after_2017
        ) VALUES (?,?,?,?,?,?,?,?)
        """,
        RAW_DATA,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate a synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)
