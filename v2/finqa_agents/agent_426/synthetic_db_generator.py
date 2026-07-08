import argparse
import sqlite3
import os

"""
This script generates the minimal synthetic SQLite database that is sufficient to
answer the question:
"What was the increase in total operating revenues in 2013?"

Schema design rationale
-----------------------
Only one metric is required: Total Operating Revenues for 2012 and 2013 (the
question is specifically about the *increase* during 2013).

Table: operating_revenues
    year                INTEGER  PRIMARY KEY
    total_revenue_mil   INTEGER  -- stored in millions of USD

For completeness – and to mirror the original excerpt – we also store the 2014
value, but it is not needed for the computation.  Extra data will be added in
later, augmented versions of the database to increase task complexity.
"""

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS operating_revenues (
            year INTEGER PRIMARY KEY,
            total_revenue_mil INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    data = [
        # (year, total operating revenues in millions of USD)
        (2012, 20926),
        (2013, 21963),
        (2014, 23988),  # included for realism, not strictly required
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO operating_revenues (year, total_revenue_mil) VALUES (?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    # Create the DB
    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
