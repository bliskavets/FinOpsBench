import argparse
import os
import sqlite3
from pathlib import Path


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Drop tables if they already exist to keep generator idempotent
    cur.execute("DROP TABLE IF EXISTS reserve_summary")
    cur.execute("DROP TABLE IF EXISTS loss_expense_incurred")

    # Table holding unpaid loss & loss expense reserves (amounts expressed in billions of USD)
    cur.execute(
        """
        CREATE TABLE reserve_summary (
            year INTEGER PRIMARY KEY,
            gross_billion REAL NOT NULL,
            net_billion   REAL NOT NULL
        )
        """
    )

    # Table holding losses and loss expenses incurred (amounts expressed in millions of USD)
    cur.execute(
        """
        CREATE TABLE loss_expense_incurred (
            year INTEGER PRIMARY KEY,
            net_million REAL NOT NULL
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert sample reserve data (billions)
    reserve_rows = [
        (2008, 37.176, 23.592),  # fabricated values for 2008
        (2009, 37.8,   25.0),    # values needed for the question
    ]
    cur.executemany(
        "INSERT INTO reserve_summary (year, gross_billion, net_billion) VALUES (?, ?, ?)",
        reserve_rows,
    )

    # Insert sample incurred loss data (millions)
    loss_rows = [
        (2008, 7603),   # fabricated
        (2009, 7422),   # value needed for the question
    ]
    cur.executemany(
        "INSERT INTO loss_expense_incurred (year, net_million) VALUES (?, ?)",
        loss_rows,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be created",
    )
    args = parser.parse_args()

    # Ensure the directory exists
    Path(os.path.dirname(args.output) or ".").mkdir(parents=True, exist_ok=True)

    # Remove existing file to avoid stale data between runs
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
