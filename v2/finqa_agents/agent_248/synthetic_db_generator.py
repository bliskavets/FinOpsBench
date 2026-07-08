import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py
------------------------
This script builds a minimal SQLite database that represents the net operating
loss (NOL) carry-forwards described in the scenario.  Only the data that is
required to compute the answer to the question (the total NOL carry-forwards)
are inserted.  The table layout purposefully mirrors the structure of the
disclosed markdown table so that higher-level tools can query the database and
piece together the final answer in several hops.

Schema
======
Table: nol_carryforwards
    id           INTEGER PRIMARY KEY AUTOINCREMENT
    years_range  TEXT                -- e.g. "2011-2015", "total"
    jurisdiction TEXT                -- "federal", "state", "foreign"
    amount       INTEGER             -- amount (in thousands of USD)
"""

TABLE_DEFINITION = """
CREATE TABLE IF NOT EXISTS nol_carryforwards (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    years_range  TEXT NOT NULL,
    jurisdiction TEXT NOT NULL,
    amount       INTEGER NOT NULL
);
"""

# The data points derived directly from the markdown table in the scenario
RAW_DATA = [
    # years_range, federal, state, foreign
    ("2011-2015", 2014,     2014,     503),
    ("2016-2020", 2014,     331315,   5509),
    ("2021-2025", 774209,   576780,   2014),
    ("2026-2030", 423398,   279908,   92412),
    ("total",     1197607,  1188003,  98424),
]


def populate_db(cursor):
    """Insert rows for each jurisdiction and period into the database."""
    insert_stmt = "INSERT INTO nol_carryforwards (years_range, jurisdiction, amount) VALUES (?,?,?);"
    for years_range, federal_amt, state_amt, foreign_amt in RAW_DATA:
        cursor.execute(insert_stmt, (years_range, "federal", federal_amt))
        cursor.execute(insert_stmt, (years_range, "state", state_amt))
        cursor.execute(insert_stmt, (years_range, "foreign", foreign_amt))


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB with NOL carry-forwards data.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written.")
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists
    if db_path.parent and not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Build schema and populate data
    cur.executescript(TABLE_DEFINITION)
    # Clear existing data to make script idempotent
    cur.execute("DELETE FROM nol_carryforwards;")
    populate_db(cur)
    conn.commit()
    conn.close()

    print(f"Synthetic finance DB generated at {db_path.resolve()}")


if __name__ == "__main__":
    main()