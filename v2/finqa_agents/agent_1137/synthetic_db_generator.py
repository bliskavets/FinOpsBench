import argparse
import sqlite3
from pathlib import Path

def create_schema(conn: sqlite3.Connection):
    """Create minimal schema required to compute the cost per tower for an acquisition."""
    cur = conn.cursor()

    # A single table holding the information we need. We keep committed and completed site counts
    # even though we will only need one of them for the initial version. This paves the way for
    # adding more complexity later on (e.g., having to decide which column is relevant).
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS acquisitions (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            purchase_price_million REAL NOT NULL,   -- aggregate price expressed in millions of USD
            committed_sites INTEGER NOT NULL,       -- the "up-to" number of sites in the contract
            completed_sites INTEGER                 -- sites actually transferred by a certain date
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Populate the database with the Colombia Movil acquisition record (plus a straw-man extra row)."""
    cur = conn.cursor()

    # The real row we care about
    cur.execute(
        """
        INSERT INTO acquisitions (id, name, purchase_price_million, committed_sites, completed_sites)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            1,
            "Colombia Movil Acquisition",
            182.0,  # million USD
            2126,   # sites covered by the agreement ("up to" value)
            1526    # sites actually transferred through Dec 31 2012
        ),
    )

    # An extra unrelated acquisition to keep things realistic
    cur.execute(
        """
        INSERT INTO acquisitions (id, name, purchase_price_million, committed_sites, completed_sites)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            2,
            "AlphaTel Towers Purchase",
            75.5,
            820,
            820,
        ),
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite database should be created.",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
