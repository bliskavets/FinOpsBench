import argparse
import sqlite3
from pathlib import Path

"""
Synthetic DB Generator (initial version)
---------------------------------------
This script creates the *minimal* SQLite schema necessary for computing the
percentage change in Citigroup parent-company long-term-debt maturities from
2010 to 2011.

Schema (v1):
    long_term_debt_maturities
        id              INTEGER PRIMARY KEY AUTOINCREMENT
        entity          TEXT            -- Name of the reporting entity
        year            INTEGER         -- Calendar year (e.g. 2010)
        amount_millions INTEGER         -- Amount of long-term debt due that year (in millions of USD)

Only the rows required for the correct answer are inserted, i.e. Citigroup
Parent Company for 2010 and 2011.  Additional years / entities will be added
in the *augmented* generator (next task).
"""

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS long_term_debt_maturities (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            entity          TEXT NOT NULL,
            year            INTEGER NOT NULL,
            amount_millions INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def insert_initial_rows(conn: sqlite3.Connection) -> None:
    data = [
        # entity, year, amount_millions
        ("Citigroup Parent Company", 2010, 18030),
        ("Citigroup Parent Company", 2011, 20435),
    ]
    conn.executemany(
        "INSERT INTO long_term_debt_maturities (entity, year, amount_millions) VALUES (?, ?, ?);",
        data,
    )
    conn.commit()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be created/overwritten",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    # (Re)create database
    conn = sqlite3.connect(args.output)

    try:
        create_schema(conn)
        insert_initial_rows(conn)
        print(f"Synthetic DB successfully written to {args.output}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
