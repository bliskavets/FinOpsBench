import argparse
import sqlite3
from pathlib import Path

"""
This script creates the MINIMUM database schema required for answering the
question:
    "what are the total financial obligations as of december 31 , 2107?"

Only the data strictly necessary to compute the answer is inserted.  More
complex / distracting data will be added later in the augmented version of this
script.

Schema
------
FinancingObligations
    year                INTEGER  -- calendar year (e.g., 2017)
    total_million       REAL     -- total obligation in millions of USD
    short_term_million  REAL     -- sub-component (not needed for the answer)
    long_term_million   REAL     -- sub-component (not needed for the answer)
PRIMARY KEY (year)
"""

def create_schema(conn: sqlite3.Connection):
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS FinancingObligations (
            year                INTEGER PRIMARY KEY,
            total_million       REAL    NOT NULL,
            short_term_million  REAL,
            long_term_million   REAL
        );
        """
    )
    conn.commit()

def seed_data(conn: sqlite3.Connection):
    # Purge existing for idempotency
    conn.execute("DELETE FROM FinancingObligations;")

    rows = [
        (2017, 39.6, 1.9, 37.7),  # <- the figure required for the correct answer
        (2016, 41.2, 2.0, 39.2),
        (2015, 42.5, 2.1, 40.4)
    ]
    conn.executemany(
        "INSERT INTO FinancingObligations (year, total_million, short_term_million, long_term_million)\n         VALUES (?, ?, ?, ?);",
        rows,
    )
    conn.commit()

def main():
    parser = argparse.ArgumentParser(description="Create synthetic finance DB for operating-lease scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved.")
    args = parser.parse_args()

    db_path = Path(args.output)
    conn = sqlite3.connect(db_path)

    create_schema(conn)
    seed_data(conn)

    conn.close()
    print(f"Synthetic finance DB created at {db_path.resolve()}")

if __name__ == "__main__":
    main()