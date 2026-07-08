import argparse
import sqlite3
from datetime import datetime

"""
This script creates a very small synthetic sqlite database that is **just enough**
to allow a solution for the question:

    "What was the total cash dividend paid to holders of common stock as of
    February 12, 2012?"

The database contains two tables:

1. dividends
   Columns:
        id                INTEGER PRIMARY KEY
        announcement_date TEXT    -- ISO-8601 date the dividend was approved
        record_date       TEXT    -- record date for the dividend (not used here but realistic)
        per_share_amount  REAL    -- cash amount per share in USD
        description       TEXT

2. holder_records
   Columns:
        id            INTEGER PRIMARY KEY
        reference_date TEXT   -- ISO-8601 date the holder count was measured
        holder_count   INTEGER
        note           TEXT

Only the rows necessary to compute the correct answer are inserted, plus a few
irrelevant rows so the environment is not entirely trivial.
"""

def create_tables(con: sqlite3.Connection):
    cur = con.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS dividends (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            announcement_date TEXT NOT NULL,
            record_date TEXT NOT NULL,
            per_share_amount REAL NOT NULL,
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS holder_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reference_date TEXT NOT NULL,
            holder_count INTEGER NOT NULL,
            note TEXT
        );
        """
    )
    con.commit()


def seed_dividends(con: sqlite3.Connection):
    cur = con.cursor()

    # Older historical dividends (noise)
    historical_dividends = [
        ("2009-11-15", "2009-12-01", 0.05, "Initial quarterly dividend Q4-2009"),
        ("2010-01-15", "2010-03-31", 0.07, "Quarterly dividend Q1-2010"),
        ("2010-04-15", "2010-06-30", 0.07, "Quarterly dividend Q2-2010"),
        ("2010-07-15", "2010-09-30", 0.07, "Quarterly dividend Q3-2010"),
        ("2010-10-15", "2010-12-31", 0.07, "Quarterly dividend Q4-2010"),
        ("2011-01-14", "2011-03-31", 0.09, "Quarterly dividend Q1-2011"),
        ("2011-04-15", "2011-06-30", 0.09, "Quarterly dividend Q2-2011"),
        ("2011-07-15", "2011-09-30", 0.09, "Quarterly dividend Q3-2011"),
        ("2011-10-17", "2011-12-31", 0.09, "Quarterly dividend Q4-2011"),
    ]

    # The dividend relevant for the question
    january_2012_dividend = (
        "2012-01-20",  # announcement / board approval date (in January 2012)
        "2012-02-16",  # record date mentioned in scenario text
        0.11,
        "Quarterly dividend approved January 2012 payable March 2012",
    )

    for row in historical_dividends + [january_2012_dividend]:
        cur.execute(
            "INSERT INTO dividends (announcement_date, record_date, per_share_amount, description) VALUES (?,?,?,?);",
            row,
        )

    con.commit()


def seed_holder_records(con: sqlite3.Connection):
    cur = con.cursor()

    # Some unrelated earlier holder counts (noise)
    historical_holders = [
        ("2011-02-15", 38, "Pre-2011 count"),
        ("2011-08-15", 40, "Mid-2011 count"),
    ]

    # The holder count that matters. The scenario says
    # "There were 41 holders of record of our common stock as of February 16, 2012."
    relevant_holders = ("2012-02-16", 41, "Number of holders disclosed in 10-K")

    for row in historical_holders + [relevant_holders]:
        cur.execute(
            "INSERT INTO holder_records (reference_date, holder_count, note) VALUES (?,?,?);",
            row,
        )

    con.commit()


def build_database(db_path: str):
    con = sqlite3.connect(db_path)
    try:
        create_tables(con)
        seed_dividends(con)
        seed_holder_records(con)
    finally:
        con.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated sqlite database will be stored",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic finance database created at: {args.output}")


if __name__ == "__main__":
    main()
