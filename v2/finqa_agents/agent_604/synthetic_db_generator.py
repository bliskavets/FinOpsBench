import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py
-------------------------
This script creates a **very small** SQLite database that contains enough
information to answer the question:

    "In Q1 2008, what was the average cost per share for repurchased shares
    in that quarter?"

The idea is to give the downstream agent a structured source of truth rather
than forcing it to parse the original narrative.  More sophisticated / noisy
schemas get introduced later in the *augmented* generator.
"""

def create_tables(conn: sqlite3.Connection):
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS repurchases (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year     INTEGER NOT NULL,
            fiscal_quarter  TEXT    NOT NULL,   -- e.g. 'Q1', 'Q2'
            description     TEXT    NOT NULL,   -- e.g. 'Q1 2008 repurchases'
            shares_million  REAL    NOT NULL,   -- number of shares in millions
            cost_million    REAL    NOT NULL    -- aggregate cost in millions of USD
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Insert a *minimal* set of rows needed to answer the question plus a few
    distractors so that the table does not look trivially small.
    """
    data_rows = [
        (2007, "Q4", "Q4 2007 repurchases", 8.89557, 385.1),  # aggregated number from scenario
        (2008, "Q1", "Q1 2008 repurchases", 4.3, 163.7),      # <-- THIS ROW IS NEEDED
        (2008, "Q2", "Q2 2008 repurchases", 3.1, 140.2),      # made-up distractor
        (2008, "Q3", "Q3 2008 repurchases", 2.7, 102.0)       # made-up distractor
    ]

    conn.executemany(
        """
        INSERT INTO repurchases
            (fiscal_year, fiscal_quarter, description, shares_million, cost_million)
        VALUES (?, ?, ?, ?, ?);
        """,
        data_rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start fresh each time

    with sqlite3.connect(db_path) as conn:
        create_tables(conn)
        seed_data(conn)

    print(f"Synthetic database created at: {db_path.resolve()}")


if __name__ == "__main__":
    main()
