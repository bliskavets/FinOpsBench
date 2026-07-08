import argparse
import sqlite3

"""
This script creates a *minimal* synthetic sqlite database that mirrors the
portion of the disclosure table needed to compute the answer.

Schema
------
contractual_obligations
    id                INTEGER PRIMARY KEY
    obligation_type   TEXT              -- e.g. "operating leases"
    total_amount_mln  REAL              -- amount in millions

Only the rows that appear in the original table are inserted so that higher
layers (tools / plans) can derive the required percentage.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS contractual_obligations (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            obligation_type  TEXT UNIQUE,
            total_amount_mln REAL
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Insert the rows from the narrative table."""
    data = [
        ("debt", 825.0),
        ("operating leases", 72.6),
        ("interest on debt", 30.8),
        ("pension obligations", 6.1),
        ("capital commitment obligations", 0.6),
        ("purchase and other commitments", 16.4),
        ("total contractual cash obligations", 951.5),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO contractual_obligations (obligation_type, total_amount_mln) VALUES (?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database should be written",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
