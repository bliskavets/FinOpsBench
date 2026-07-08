import argparse
import sqlite3

"""
Synthetic DB Generator for the Aeronautics Backlog Scenario
---------------------------------------------------------
This script creates a very small SQLite database that contains only the
information required to answer the question:
    "what was the average backlog at year-end in millions from 2013 to 2015?"

Schema
======
Table: backlog_year_end
    year            INTEGER PRIMARY KEY
    backlog_million INTEGER          -- backlog at year-end (in millions)

Data
====
The table is populated with the backlog values directly taken from the
markdown table in the scenario description.

    Year    Backlog (millions)
    2013    28000
    2014    27600
    2015    31800

No other tables are created in this 0minimal1 version of the database.

Usage
=====
python synthetic_db_generator.py --output synthetic_finance.db
"""

def create_connection(db_path: str):
    """Establish a connection to the SQLite database (creates the file if it does not exist)."""
    conn = sqlite3.connect(db_path)
    return conn


def create_schema(conn: sqlite3.Connection):
    """Create the backlog_year_end table."""
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS backlog_year_end (
            year INTEGER PRIMARY KEY,
            backlog_million INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic backlog data for 2013-2015."""
    data = [
        (2013, 28000),
        (2014, 27600),
        (2015, 31800),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO backlog_year_end (year, backlog_million) VALUES (?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Create synthetic finance DB for backlog question")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()