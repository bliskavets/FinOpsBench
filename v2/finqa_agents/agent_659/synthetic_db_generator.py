import argparse
import sqlite3
from datetime import datetime

# --------------------------------------------------------------------------------------
# Synthetic Database Generator for Financial Scenario
# --------------------------------------------------------------------------------------
# This script creates a SQLite database that models cumulative return figures for
# multiple market benchmarks over a series of fiscal-year end dates.  The structure is
# intentionally simple for the initial environment: a single table with one row per
# (entity, date) pair.
# --------------------------------------------------------------------------------------

CUMULATIVE_RETURN_DATA = {
    "lkq corporation": {
        "2007-12-31": 100,
        "2008-12-31": 55,
        "2009-12-31": 93,
        "2010-12-31": 108,
        "2011-12-31": 143,
        "2012-12-31": 201,
    },
    "nasdaq stock market (u.s.) index": {
        "2007-12-31": 100,
        "2008-12-31": 59,
        "2009-12-31": 86,
        "2010-12-31": 100,
        "2011-12-31": 98,
        "2012-12-31": 114,
    },
    "peer group": {
        "2007-12-31": 100,
        "2008-12-31": 83,
        "2009-12-31": 100,
        "2010-12-31": 139,
        "2011-12-31": 187,
        "2012-12-31": 210,
    },
}


DDL = """
CREATE TABLE IF NOT EXISTS cumulative_returns (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity TEXT NOT NULL,
    report_date TEXT NOT NULL,  -- stored as ISO date string YYYY-MM-DD
    value REAL NOT NULL,
    UNIQUE(entity, report_date)
);
"""


def populate_db(conn: sqlite3.Connection):
    """Insert the hard-coded cumulative return data into the database."""
    cur = conn.cursor()
    for entity, date_map in CUMULATIVE_RETURN_DATA.items():
        for date_str, value in date_map.items():
            # Validate ISO format
            try:
                datetime.strptime(date_str, "%Y-%m-%d")
            except ValueError:
                raise ValueError(f"Date {date_str} is not in YYYY-MM-DD format")
            cur.execute(
                "INSERT OR IGNORE INTO cumulative_returns (entity, report_date, value) VALUES (?, ?, ?)",
                (entity.lower(), date_str, value),
            )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic financial SQLite DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the DB will be created")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(DDL)
        populate_db(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
