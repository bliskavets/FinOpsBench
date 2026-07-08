import argparse
import sqlite3
from pathlib import Path


def create_connection(db_path: Path):
    """Create a SQLite connection (and file if it does not yet exist)."""
    conn = sqlite3.connect(db_path)
    return conn


def initialise_schema(conn: sqlite3.Connection):
    """Create the minimal schema required for the task."""
    cur = conn.cursor()

    # Only one table is strictly necessary for the basic environment.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS repurchase_periods (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            period_label      TEXT NOT NULL,
            window_start      TEXT,          -- optional ISO date string
            window_end        TEXT,          -- optional ISO date string
            shares_purchased  INTEGER NOT NULL,
            average_price     REAL    NOT NULL  -- USD per share
        );
        """
    )

    conn.commit()


def populate_minimal_data(conn: sqlite3.Connection):
    """Insert the figures that appear in the disclosure excerpt.

    These are the three fiscal periods that comprise the *last three
    months of 2018*.
    """

    data = [
        {
            "period_label": "Sep 30 2018 – Nov 3 2018",
            "window_start": "2018-09-30",
            "window_end": "2018-11-03",
            "shares_purchased": 543_900,
            "average_price": 42.64,
        },
        {
            "period_label": "Nov 4 2018 – Dec 1 2018",
            "window_start": "2018-11-04",
            "window_end": "2018-12-01",
            "shares_purchased": 650_048,
            "average_price": 44.49,
        },
        {
            "period_label": "Dec 2 2018 – Dec 29 2018",
            "window_start": "2018-12-02",
            "window_end": "2018-12-29",
            "shares_purchased": 1_327_657,
            "average_price": 42.61,
        },
    ]

    cur = conn.cursor()

    cur.executemany(
        """
        INSERT INTO repurchase_periods (
            period_label, window_start, window_end, shares_purchased, average_price
        ) VALUES (
            :period_label, :window_start, :window_end, :shares_purchased, :average_price
        );
        """,
        data,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic SQLite DB representing issuer share repurchases.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()

    # Create (or overwrite) the database file.
    if db_path.exists():
        db_path.unlink()

    conn = create_connection(db_path)
    try:
        initialise_schema(conn)
        populate_minimal_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
