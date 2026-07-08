import argparse
import sqlite3
from pathlib import Path


def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    # A very small schema sufficient for the current question.
    # We purposefully keep it minimal at this stage – it will be
    # extended in the augmented version.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segment_financials (
            segment TEXT NOT NULL,
            metric  TEXT NOT NULL,
            year    INTEGER NOT NULL,
            value_millions INTEGER NOT NULL,
            PRIMARY KEY (segment, metric, year)
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Insert just enough data to answer the question."""

    rows = [
        # Institutional Client Services – Pre-Tax Earnings
        ("Institutional Client Services", "Pre-Tax Earnings", 2012, 5634),
        ("Institutional Client Services", "Pre-Tax Earnings", 2013, 3929),
        ("Institutional Client Services", "Pre-Tax Earnings", 2014, 4317),
        # A handful of extra, distractor rows – not required but harmless
        ("Institutional Client Services", "Total Net Revenues", 2013, 15721),
        ("Institutional Client Services", "Total Net Revenues", 2014, 15197),
        ("Investment Banking", "Pre-Tax Earnings", 2013, 2500),
        ("Investment Banking", "Pre-Tax Earnings", 2014, 2800),
    ]

    cur = conn.cursor()
    cur.executemany(
        """
        INSERT OR REPLACE INTO segment_financials (segment, metric, year, value_millions)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the sqlite database file to create.")
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start fresh each time

    conn = sqlite3.connect(db_path)

    try:
        create_tables(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
