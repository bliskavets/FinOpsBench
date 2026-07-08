import argparse
import sqlite3
from pathlib import Path

"""
Synthetic DB generator for the BlackRock non-operating income scenario (basic version).
Creates the minimum schema and data necessary to compute the requested percentage for 2013.

Schema:
    metrics(
        year INTEGER,
        metric TEXT,           -- e.g. "nonoperating_income_gaap", "nonoperating_income_adjusted"
        value REAL,            -- stored in millions of USD, sign included
        PRIMARY KEY (year, metric)
    )
"""

def populate_basic_data(conn: sqlite3.Connection):
    """Insert the rows strictly required to answer the question."""
    rows = [
        # year, metric, value (in millions)
        (2013, "nonoperating_income_gaap", 116),
        (2013, "nonoperating_income_less_nci_adjusted", 7),
        # A couple of extra years (not strictly necessary, but realistic)
        (2012, "nonoperating_income_gaap", -54),
        (2012, "nonoperating_income_less_nci_adjusted", -42),
        (2011, "nonoperating_income_gaap", -114),
        (2011, "nonoperating_income_less_nci_adjusted", -113),
    ]
    conn.executemany("INSERT OR REPLACE INTO metrics(year, metric, value) VALUES (?,?,?)", rows)
    conn.commit()


def create_schema(conn: sqlite3.Connection):
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS metrics(
            year    INTEGER,
            metric  TEXT,
            value   REAL,
            PRIMARY KEY (year, metric)
        );
        """
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic finance SQLite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the DB will be written.")
    args = parser.parse_args()

    db_path = Path(args.output)
    # Remove existing db to start fresh
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_basic_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()