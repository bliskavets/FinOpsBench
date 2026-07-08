import argparse
import os
import sqlite3


def create_connection(db_path: str):
    """Create a SQLite connection (and the file if it does not yet exist)."""
    conn = sqlite3.connect(db_path)
    return conn


def init_schema(conn: sqlite3.Connection):
    """Create the minimal schema necessary for the task."""
    cur = conn.cursor()
    # Drop table if it already exists to keep the script idempotent
    cur.execute("DROP TABLE IF EXISTS trade_receivables")
    cur.execute(
        """
        CREATE TABLE trade_receivables (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            line_item TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount_millions INTEGER NOT NULL  -- amount expressed in millions of USD
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic rows required to answer the question."""
    rows = [
        #   line_item,                       year, amount (in millions)
        ("total_trade_receivables_net",       2016, 1639),
        ("total_trade_receivables_net",       2015, 1731),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO trade_receivables (line_item, year, amount_millions) VALUES (?, ?, ?)",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic finance SQLite DB for the benchmark task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    # Remove existing DB file to keep the script fully reproducible
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = create_connection(args.output)
    try:
        init_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
