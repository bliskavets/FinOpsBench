import argparse
import sqlite3
from pathlib import Path

"""
This generator creates a minimal SQLite database that reflects the portion of the
financial statement needed to answer the question:
     "What is the difference between the average and the 2014's operating margin?"

Only the information strictly required for the calculation is inserted to keep the
schema concise at this stage.  Later steps will build on this foundation.
Schema
------
operating_metrics
    year                INTEGER  PRIMARY KEY
    operating_margin     REAL     -- stored as a pure percentage number, e.g. 21.0
"""

DATA = [
    (2014, 21.0),
    (2013, 19.8),
    (2012, 19.6),
]

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS operating_metrics (
            year             INTEGER PRIMARY KEY,
            operating_margin REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO operating_metrics (year, operating_margin) VALUES (?, ?);",
        DATA,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # remove existing to ensure idempotency

    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        populate_data(conn)

    print(f"Synthetic database created at: {db_path.resolve()}")


if __name__ == "__main__":
    main()
