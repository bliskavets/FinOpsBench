import argparse
import sqlite3
import os

"""
This script creates a synthetic SQLite database that holds the minimal set of
information necessary to answer the question:
    "what percentage of total doors is the united states and canada geography?"

Schema (minimal version):
-----------------------------------------------------------------
    distribution_channels
        - id               INTEGER PRIMARY KEY
        - location         TEXT NOT NULL
        - number_of_doors  INTEGER NOT NULL
-----------------------------------------------------------------

Two records are strictly necessary (US/Canada & Total).  A third, unrelated
record (Europe) is also inserted so that the table resembles the original
excerpt while still remaining minimal.

Running example:
    python synthetic_db_generator.py --output synthetic_finance.db

The script will overwrite any existing DB at the same path.
"""

def build_database(db_path: str):
    # Remove existing file if any to guarantee idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE distribution_channels (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            location        TEXT NOT NULL,
            number_of_doors INTEGER NOT NULL
        );
        """
    )

    # Insert the rows needed for computation.
    rows = [
        ("united states and canada", 5943),
        ("europe",                     3919),  # extra, not needed for answer but mirrors scenario
        ("total",                      9955),
    ]
    cur.executemany(
        "INSERT INTO distribution_channels (location, number_of_doors) VALUES (?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored"
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()