import argparse
import sqlite3
import os

"""
Synthetic Database Generator
---------------------------
Creates a very small SQLite database that holds historical annual average
benchmark prices for different energy commodities.  Only the data necessary
for the current evaluation question (WTI crude oil 2010-2012) is inserted, but
schema is general enough for extension in later steps.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Central table storing yearly average prices for various benchmarks.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS benchmark_prices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            benchmark TEXT NOT NULL,
            year INTEGER NOT NULL,
            average_price REAL NOT NULL,
            UNIQUE(benchmark, year)
        );
        """
    )
    conn.commit()


def populate_initial_data(conn: sqlite3.Connection):
    """Insert the precise figures needed for the task."""
    data = [
        ("wti crude oil", 2010, 79.61),
        ("wti crude oil", 2011, 95.11),
        ("wti crude oil", 2012, 94.15),
        # Extra non-relevant rows can be added in augmented generator later.
    ]

    cur = conn.cursor()
    cur.executemany(
        """
        INSERT OR IGNORE INTO benchmark_prices (benchmark, year, average_price)
        VALUES (?, ?, ?);
        """,
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved"
    )
    args = parser.parse_args()

    # Ensure output directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    # (Re)create DB from scratch
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_initial_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
