import argparse
import os
import sqlite3

"""
synthetic_db_generator.py
------------------------
Creates a small SQLite database that captures the minimum amount of structured
information required to answer the question:

    "how much more cash was held in 2017 than 2016? (in million$)"

Schema (very small and focused):

Table: liquidity_resources
    year INTEGER PRIMARY KEY
    cash_and_cash_equivalents INTEGER  -- stored in millions of dollars

Only two records are strictly necessary, but additional records can easily be
added later in the augmented generator.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS liquidity_resources (
            year INTEGER PRIMARY KEY,
            cash_and_cash_equivalents INTEGER
        );
        """
    )
    conn.commit()


def populate_seed_data(conn: sqlite3.Connection):
    """Insert the seed data that reflects the numbers from the scenario."""
    data = [
        (2016, 6091),  # cash & cash equivalents for 2016 (in millions)
        (2017, 6894),  # cash & cash equivalents for 2017 (in millions)
    ]
    conn.executemany(
        "INSERT OR REPLACE INTO liquidity_resources (year, cash_and_cash_equivalents) VALUES (?, ?);",
        data,
    )
    conn.commit()


def generate_database(output_path: str):
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        populate_seed_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate the synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written.",
    )
    args = parser.parse_args()

    generate_database(args.output)
    print(f"Synthetic database generated at: {args.output}")


if __name__ == "__main__":
    main()
