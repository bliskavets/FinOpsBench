import argparse
import os
import sqlite3
from datetime import datetime


def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema for storing non-controlling interest data."""
    cur = conn.cursor()

    # Core table that will be queried by the tools in the next steps
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS noncontrolling_income (
            year INTEGER PRIMARY KEY,
            net_income_million REAL NOT NULL
        );
        """
    )

    # Commit so the table exists before we try to populate it
    conn.commit()


def populate_core_data(conn: sqlite3.Connection):
    """Insert the figures required to answer the question.

    2008  ->  8.1  million
    2009  -> 28.9  million
    """
    data = [
        (2008, 8.1),
        (2009, 28.9),
    ]
    conn.executemany(
        """INSERT OR REPLACE INTO noncontrolling_income (year, net_income_million)
               VALUES (?, ?);""",
        data,
    )
    conn.commit()


def populate_decoy_data(conn: sqlite3.Connection):
    """Optionally add some unrelated financial figures so the DB is not trivially small.
    These rows are NOT necessary for the initial solution but will be useful once we
    introduce tools that can distract an agent in later steps.
    """
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS goodwill_impairment (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER,
            asset_type TEXT,
            amount_thousand REAL
        );
        """
    )
    decoy_rows = [
        (2009, "goodwill", 136800),
        (2009, "trademark", 10000),
        (2009, "other long-lived assets", 864),
        (2009, "total", 147664),
    ]
    cur.executemany(
        "INSERT INTO goodwill_impairment (fiscal_year, asset_type, amount_thousand) VALUES (?, ?, ?);",
        decoy_rows,
    )
    conn.commit()


def generate_database(path: str):
    # Ensure folder exists
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    
    # If a file already exists, remove it so the script is idempotent
    if os.path.exists(path):
        os.remove(path)

    with sqlite3.connect(path) as conn:
        create_schema(conn)
        populate_core_data(conn)
        populate_decoy_data(conn)
        # Vacuum to make DB compact
        conn.execute("VACUUM;")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for agentic evaluation.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created. Defaults to synthetic_finance.db in current directory.",
    )
    args = parser.parse_args()

    generate_database(args.output)

    print(f"Synthetic finance database created at {args.output} (generated on {datetime.utcnow()} UTC)")