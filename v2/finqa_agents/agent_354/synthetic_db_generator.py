import argparse
import sqlite3
import os

# Contribution data derived from the scenario text
CONTRIBUTIONS = [
    (2000, 1593000),  # year, amount in dollars
    (2001, 1540000),
    (2002, 979000)
]

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Only one table is needed at this stage
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS retirement_contributions (
            year INTEGER PRIMARY KEY,
            amount INTEGER NOT NULL  -- stored in whole dollars
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO retirement_contributions(year, amount) VALUES (?, ?);",
        CONTRIBUTIONS,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB containing 401k contribution data")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be written",
    )
    args = parser.parse_args()

    # Remove existing DB if present to avoid stale data problems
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