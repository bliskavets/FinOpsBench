import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py
------------------------
This script creates a minimal SQLite database that contains only the information
required to answer the question:
    "In 2006 what was the ratio of the long-term debt payments due dealer
    remarketable securities to the medium-term notes?"

Schema (very small by design at this stage)
==========================================
Table: debt_payments_2006
    id INTEGER PRIMARY KEY AUTOINCREMENT
    instrument TEXT                -- e.g. "dealer remarketable securities"
    amount_millions REAL           -- numeric amount (in millions USD) due in 2006

Only the two necessary rows are inserted (values derived from the scenario):
    • dealer remarketable securities – 350
    • medium-term notes            – 62

If the script is executed with
    python synthetic_db_generator.py --output synthetic_finance.db
it will create/overwrite the file `synthetic_finance.db` with the table and data.
"""

def create_connection(db_path: Path):
    """Create a SQLite connection (and file if it does not yet exist)."""
    conn = sqlite3.connect(db_path)
    return conn


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Drop table if it exists so repeated runs start cleanly.
    cur.execute("DROP TABLE IF EXISTS debt_payments_2006;")
    # Create the single table needed for the initial environment.
    cur.execute(
        """
        CREATE TABLE debt_payments_2006 (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            instrument TEXT NOT NULL,
            amount_millions REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the hard-coded rows that capture the scenario details."""
    data = [
        ("dealer remarketable securities", 350.0),
        ("medium-term notes", 62.0),
    ]
    conn.executemany(
        "INSERT INTO debt_payments_2006 (instrument, amount_millions) VALUES (?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists
    if not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = create_connection(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()

    print(f"Synthetic database created at: {db_path.resolve()}")


if __name__ == "__main__":
    main()