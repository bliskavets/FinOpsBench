import argparse
import sqlite3
from pathlib import Path

"""Synthetic DB generator (initial version).

This generator creates the minimum schema required to compute the
percentage increase in the accrued balance for interest & penalties
between 2015 and 2016.  A single table – `balances` – is sufficient at
this stage.  The table stores the balance amount for a given fiscal
`year` and `category`.

Only the rows strictly necessary to solve the task are populated.  The
augmented generator introduced later in the pipeline will add more
tables, rows, and potential distractors.
"""

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    # Drop if it already exists (idempotency for repeated runs)
    cur.execute("DROP TABLE IF EXISTS balances")
    # Minimal schema
    cur.execute(
        """
        CREATE TABLE balances (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            year     INTEGER NOT NULL,
            category TEXT    NOT NULL,
            amount   REAL    NOT NULL
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    rows = [
        # Only the data relevant to the task
        (2016, "interest_and_penalties_accrued", 9.8),
        (2015, "interest_and_penalties_accrued", 7.5),
    ]
    cur.executemany(
        "INSERT INTO balances (year, category, amount) VALUES (?, ?, ?)", rows
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB (initial version)")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
