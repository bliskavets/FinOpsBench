import argparse
import sqlite3
import os

"""
This script generates a **minimal** SQLite database that contains all the
information required to answer the question:

    "What percentage of the total for 2015 were due to operating leases?"

Schema chosen (very small on purpose):
    commitments (
        year                INTEGER,
        commitment_type     TEXT,
        amount_millions     REAL,
        PRIMARY KEY (year, commitment_type)
    )

Only six rows (the 2015 breakdown) are inserted.  The total for the year can be
obtained by summing `amount_millions` for year = 2015, so we do **not** store a
separate total table at this basic-difficulty stage.
"""

def create_connection(db_path: str) -> sqlite3.Connection:
    # Ensure directory exists
    os.makedirs(os.path.dirname(db_path), exist_ok=True) if os.path.dirname(db_path) else None
    conn = sqlite3.connect(db_path)
    return conn


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS commitments (
            year INTEGER NOT NULL,
            commitment_type TEXT NOT NULL,
            amount_millions REAL NOT NULL,
            PRIMARY KEY (year, commitment_type)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    data_2015 = [
        (2015, "operating leases", 427),
        (2015, "capital leases", 36),
        (2015, "long-term debt", 46),
        (2015, "endorsement contracts", 991),
        (2015, "product purchase obligations", 3688),
        (2015, "other", 309),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO commitments (year, commitment_type, amount_millions) VALUES (?, ?, ?);",
        data_2015,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database that will be generated.",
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