import argparse
import sqlite3
import os

"""
This script creates a tiny SQLite database that contains just enough
information to derive the answer to the question:
    "When PNC redeemed all shares of the series M preferred stock on
     December 10 2012, what was the total cash cost of the redemption?"

The database purposefully stores *only the atomic values* (number of
shares and price-per-share).  The final numerical answer (shares × price)
will have to be computed later by the tool/plan logic.  This design
forces an agent to perform at least one reasoning step instead of
reading the ready-made total from the database.
"""

def create_connection(path: str) -> sqlite3.Connection:
    """Create a SQLite connection (and file) at the given path."""
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    conn = sqlite3.connect(path)
    # Foreign keys off for speed – not needed here
    conn.execute("PRAGMA foreign_keys = OFF;")
    return conn


def init_schema(conn: sqlite3.Connection):
    """Create the minimal schema needed for the redemption information."""
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS redemptions (
            redemption_id   INTEGER PRIMARY KEY,
            security_series TEXT NOT NULL,
            redemption_date TEXT NOT NULL,
            shares          INTEGER NOT NULL,
            price_per_share INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic data row that will be queried later."""
    cur = conn.cursor()

    # Only the needed redemption event.
    cur.execute(
        """
        INSERT INTO redemptions (security_series, redemption_date, shares, price_per_share)
        VALUES (?, ?, ?, ?);
        """,
        (
            "Series M Preferred Stock",  # security_series
            "2012-12-10",               # redemption_date
            5001,                        # shares
            100000                       # price_per_share (USD)
        ),
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for PNC redemption question.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Output path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        init_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()