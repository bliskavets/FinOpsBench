import argparse
import sqlite3
import os

"""
This script creates a **minimal** SQLite database that contains just enough data
for an agent to answer the question:
    "What percent of total NOI is from outpatient medical?"

Schema (very small on purpose):
--------------------------------------------------------------
portfolio_summary (
    id                INTEGER PRIMARY KEY,
    property_type     TEXT UNIQUE,
    noi_usd_thousand  INTEGER,   -- NOI in thousands of USD
    pct_of_total_noi  REAL,      -- Percentage figure, e.g. 17.2 means 17.2%
    property_count    INTEGER
)
--------------------------------------------------------------
Only four rows are inserted (the same as those appearing in the original
markdown table):
    1. triple-net
    2. seniors housing operating
    3. outpatient medical   <-- the answer lives here (17.2)
    4. totals

The percentage values are stored as REAL so that tools can perform arithmetic
if they want to, yet they can always be rendered back as a string with a '%'
sign by the consumer.
"""

def create_connection(db_path: str):
    # Remove the previous DB if it exists to ensure idempotency of the generator
    if os.path.exists(db_path):
        os.remove(db_path)
    return sqlite3.connect(db_path)


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE portfolio_summary (
            id               INTEGER PRIMARY KEY,
            property_type    TEXT UNIQUE NOT NULL,
            noi_usd_thousand INTEGER NOT NULL,
            pct_of_total_noi REAL NOT NULL,
            property_count   INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_rows(conn: sqlite3.Connection):
    rows = [
        ("triple-net",               967084, 43.3, 573),
        ("seniors housing operating", 880026, 39.5, 443),
        ("outpatient medical",       384068, 17.2, 270),
        ("totals",                  2231178, 100.0, 1286),
    ]
    cur = conn.cursor()
    cur.executemany(
        """INSERT INTO portfolio_summary (property_type, noi_usd_thousand, pct_of_total_noi, property_count)
             VALUES (?, ?, ?, ?)""",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path for the SQLite DB file")
    args = parser.parse_args()

    with create_connection(args.output) as conn:
        create_schema(conn)
        populate_rows(conn)
        # Vacuum to reduce file size & ensure DB is well-formed.
        conn.execute("VACUUM;")


if __name__ == "__main__":
    main()
