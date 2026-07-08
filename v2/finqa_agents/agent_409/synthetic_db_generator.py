import argparse
import sqlite3

"""
synthetic_db_generator.py
----------------------------------
Creates a SQLite database that contains simplified information extracted from the
scenario. Only the pieces of data required to answer the question are modeled.

Schema
------
Table: multi_asset_stats
    id              INTEGER PRIMARY KEY AUTOINCREMENT
    category        TEXT UNIQUE            -- e.g. "asset allocation and balanced"
    market_change   INTEGER               -- value in millions (can be negative)
    fx_impact       INTEGER               -- value in millions (can be negative)

The agent will later need to obtain the combined impact of market_change and
fx_impact for the specific category "asset allocation and balanced".
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS multi_asset_stats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT UNIQUE,
            market_change INTEGER,
            fx_impact INTEGER
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert a minimal but realistic set of rows covering the scenario."""
    rows = [
        ("asset allocation and balanced", -6731, -3391),
        ("target date/risk", -1308, -1857),
        ("fiduciary", 627, -6373),
        ("futureadvisor", -1, 0),  # fx impact shows as 2014 in text, treat as 0 here
        ("multi-asset", -7413, -11621),
    ]
    cur = conn.cursor()
    cur.executemany(
        """INSERT OR REPLACE INTO multi_asset_stats (category, market_change, fx_impact)
               VALUES (?, ?, ?);""",
        rows,
    )
    conn.commit()


def generate_db(path: str):
    conn = sqlite3.connect(path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="Output SQLite DB file path")
    args = parser.parse_args()

    generate_db(args.output)


if __name__ == "__main__":
    main()