import argparse
import sqlite3
from pathlib import Path

"""Synthetic database generator (basic version)
This script creates a minimal SQLite database that contains the information
required to figure out the total dividend paid to holders of Visa Inc. Class C
Series II and Series III common stock.

Schema (v1):
  dividend_payments
    - id                INTEGER PRIMARY KEY
    - class_series      TEXT    -- e.g. "Class C Series II"
    - amount_billions   REAL    -- dividend amount paid (in billions of USD)

We deliberately split the dividend between Series II and Series III so that an
agent has to aggregate the two rows in order to obtain the final answer.
"""

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS dividend_payments (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            class_series    TEXT NOT NULL,
            amount_billions REAL NOT NULL
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection) -> None:
    """Insert the synthetic rows needed for the task.

    The narrative discloses that the total dividend that reduced the redemption
    price amounted to $0.105 billion.  To create a 2-hop reasoning path, we
    store the figure split evenly between the two share classes, so an agent
    must query both rows and add them together.
    """
    rows = [
        ("Class C Series II", 0.0525),
        ("Class C Series III", 0.0525),
    ]
    conn.executemany(
        "INSERT INTO dividend_payments (class_series, amount_billions) VALUES (?, ?);",
        rows,
    )
    conn.commit()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be written",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
