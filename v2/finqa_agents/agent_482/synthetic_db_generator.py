import argparse
import sqlite3

"""
Synthetic Database Generator (Step 2)
------------------------------------
Creates a minimal SQLite database that contains just enough information to
answer the question:
    "What is the percentage change in the balance of common shareholders 2019 equity in 2014?"

Schema (minimal version):
    equity_balances
        id            INTEGER PRIMARY KEY AUTOINCREMENT
        year          INTEGER           -- calendar year of the balance
        item          TEXT              -- balance sheet line item (e.g., "common shareholders 2019 equity")
        amount_mil    REAL              -- amount in millions USD

Only two rows are required for the task (years 2013 and 2014 for the target item),
but the generator can be easily extended later.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"
TARGET_ITEM = "common shareholders 2019 equity"

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS equity_balances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            item TEXT NOT NULL,
            amount_mil REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_seed_data(conn: sqlite3.Connection):
    """Insert the minimal seed data needed for the current question."""
    # Source numbers taken directly from the scenario's table (in millions USD)
    seed_rows = [
        (2014, TARGET_ITEM, 73597.0),
        (2013, TARGET_ITEM, 71267.0),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO equity_balances (year, item, amount_mil) VALUES (?, ?, ?);",
        seed_rows,
    )
    conn.commit()


def main(db_path: str):
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate a synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    main(args.output)
