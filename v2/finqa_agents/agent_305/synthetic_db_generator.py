import argparse
import os
import sqlite3


def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema needed for the task."""
    cur = conn.cursor()
    # A very small model of a balance-sheet table – just enough to answer the question
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS balance_sheet (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount REAL NOT NULL  -- stored in millions of USD
        );
        """
    )
    conn.commit()


def populate_seed_data(conn: sqlite3.Connection):
    """Insert only the rows that are strictly required to derive the answer."""
    rows = [
        (
            "cash cash equivalents and marketable securities",
            2013,
            1642.1,
        ),
        (
            "cash cash equivalents and marketable securities",
            2012,
            2590.8,
        ),
    ]
    conn.executemany(
        "INSERT INTO balance_sheet (item, year, amount) VALUES (?, ?, ?);", rows
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a minimal synthetic SQLite database for the liquidity-drop question."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to write the SQLite database file.",
    )
    args = parser.parse_args()

    # (Re)create the database file from scratch
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)

    try:
        create_schema(conn)
        populate_seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
