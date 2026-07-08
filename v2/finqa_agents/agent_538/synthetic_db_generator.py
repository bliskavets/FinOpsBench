import argparse
import sqlite3
from pathlib import Path


def create_tables(conn: sqlite3.Connection):
    """Create necessary tables for the scenario."""
    cur = conn.cursor()
    # A very small schema – only what we need for the non-augmented environment.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS stock_performance (
            company TEXT NOT NULL,
            report_date TEXT NOT NULL,
            value REAL NOT NULL,
            PRIMARY KEY(company, report_date)
        )
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Insert the minimal rows required to answer the question."""
    data = [
        ("HUM", "12/31/2010", 100),
        ("HUM", "12/31/2011", 162),
        ("HUM", "12/31/2012", 128),
        ("HUM", "12/31/2013", 195),
        ("HUM", "12/31/2014", 274),
        ("HUM", "12/31/2015", 343),
        # We can also put the two benchmark indices, though they are not required for the answer.
        ("S&P 500", "12/31/2010", 100),
        ("S&P 500", "12/31/2011", 102),
        ("S&P 500", "12/31/2012", 118),
        ("S&P 500", "12/31/2013", 157),
        ("S&P 500", "12/31/2014", 178),
        ("S&P 500", "12/31/2015", 181),
        ("Peer Group", "12/31/2010", 100),
        ("Peer Group", "12/31/2011", 110),
        ("Peer Group", "12/31/2012", 129),
        ("Peer Group", "12/31/2013", 177),
        ("Peer Group", "12/31/2014", 226),
        ("Peer Group", "12/31/2015", 239),
    ]

    cur = conn.cursor()
    cur.executemany(
        """INSERT OR REPLACE INTO stock_performance (company, report_date, value)
            VALUES (?, ?, ?)""",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_tables(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()