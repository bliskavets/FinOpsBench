import argparse
import sqlite3

"""
synthetic_db_generator.py
------------------------
Creates a minimal SQLite database that contains the information required to
answer the Motorola share-repurchase question.

Schema
------
share_repurchases
    period TEXT PRIMARY KEY               -- e.g. "10/2/05 to 10/29/05"
    avg_price_per_share REAL              -- average execution price (USD)
    max_amount_remaining REAL             -- max $ value that may yet be purchased (USD)

Only the rows strictly needed for the task are inserted, but the schema allows
for additional periods to be added later.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

def create_connection(path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def build_schema(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS share_repurchases (
            period TEXT PRIMARY KEY,
            avg_price_per_share REAL NOT NULL,
            max_amount_remaining REAL NOT NULL
        );
        """
    )
    conn.commit()

def seed_data(conn: sqlite3.Connection) -> None:
    data = [
        # period, avg_price_per_share, max_amount_remaining
        ("10/2/05 to 10/29/05", 21.16, 3367111278),
        # A couple of extra rows (not strictly necessary, but make the table look realistic)
        ("10/30/05 to 11/26/05", 22.59, 3257373024),
        ("11/27/05 to 12/31/05", 23.26, 3128512934),
    ]
    conn.executemany(
        """
        INSERT OR REPLACE INTO share_repurchases
            (period, avg_price_per_share, max_amount_remaining)
        VALUES (?,?,?);
        """,
        data,
    )
    conn.commit()

def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for share repurchase scenario")
    parser.add_argument("--output", default=DEFAULT_DB_PATH, help="Path where the SQLite DB will be stored")
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        build_schema(conn)
        seed_data(conn)
    finally:
        conn.close()

if __name__ == "__main__":
    main()
