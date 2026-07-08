import argparse
import sqlite3
import os

"""
Augmented synthetic database generator.

We de-normalise the simple single table that existed in the first task into
several related tables, add a few extra (irrelevant-to-the-question) tables
and sprinkle in some distractor data.  The answer is still attainable but now
requires JOINs / aggregation.
"""


LEASE_DATA = [
    # period_label, asset_type, rent_obligations, sublease_income
    ("2007", "office", 310.1, 38.2),  # noise
    ("2007", "equipment", 12.4, 1.1),  # noise

    ("2008", "office", 300.0, 40.0),  # main useful rows
    ("2008", "equipment", 23.9, 0.9),  # tiny extra to make totals match 323.9 & 40.9

    ("2009", "office", 285.0, 36.4),  # rest of years
    ("2009", "equipment", 15.9, 1.1),

    ("2010", "office", 251.3, 30.0),
    ("2010", "equipment", 16.4, 1.0),

    ("2011", "office", 219.2, 24.9),
    ("2011", "equipment", 14.5, 0.8),

    ("2012", "office", 186.0, 19.5),
    ("2012", "equipment", 11.9, 0.7),

    ("2013 and thereafter", "office", 820.0, 31.5),
    ("2013 and thereafter", "equipment", 51.0, 1.6),
]

# Some irrelevant guarantee data to act as a distractor for the agent
GUARANTEE_DATA = [
    (2006, 327.9),
    (2007, 327.1),
]


def create_database(db_path: str):
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Core structure – periods table, lease obligations & sub-lease incomes
    cur.execute(
        """
        CREATE TABLE periods (
            period_id INTEGER PRIMARY KEY AUTOINCREMENT,
            label TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE lease_obligations (
            obligation_id INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id INTEGER NOT NULL,
            asset_type TEXT NOT NULL,            -- e.g. office / equipment
            obligation REAL NOT NULL,
            FOREIGN KEY (period_id) REFERENCES periods(period_id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE sublease_income (
            income_id INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id INTEGER NOT NULL,
            asset_type TEXT NOT NULL,
            income REAL NOT NULL,
            FOREIGN KEY (period_id) REFERENCES periods(period_id)
        )
        """
    )

    # Irrelevant distractor table
    cur.execute(
        """
        CREATE TABLE parent_company_guarantees (
            fiscal_year INTEGER PRIMARY KEY,
            amount REAL NOT NULL
        )
        """
    )

    # Populate periods first and maintain mapping from label to id
    period_ids = {}
    for label, *_ in LEASE_DATA:
        if label not in period_ids:
            cur.execute("INSERT INTO periods(label) VALUES (?)", (label,))
            period_ids[label] = cur.lastrowid

    # Insert lease obligations & incomes rows
    for label, asset_type, obligation, income in LEASE_DATA:
        pid = period_ids[label]
        cur.execute(
            "INSERT INTO lease_obligations(period_id, asset_type, obligation) VALUES (?,?,?)",
            (pid, asset_type, obligation),
        )
        cur.execute(
            "INSERT INTO sublease_income(period_id, asset_type, income) VALUES (?,?,?)",
            (pid, asset_type, income),
        )

    # Populate distractor guarantee data
    cur.executemany(
        "INSERT INTO parent_company_guarantees(fiscal_year, amount) VALUES (?,?)",
        GUARANTEE_DATA,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to write the sqlite database",
    )
    args = parser.parse_args()

    create_database(args.output)
