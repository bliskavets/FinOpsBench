import argparse
import sqlite3
from pathlib import Path


def create_connection(db_path: str):
    """Create a database connection to a SQLite database"""
    conn = sqlite3.connect(db_path)
    return conn


def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Only the table required to answer the current question
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS benefit_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            region TEXT NOT NULL,
            period_label TEXT NOT NULL,   -- e.g. '2019' or '2024-2028'
            start_year INTEGER NOT NULL,
            end_year INTEGER NOT NULL,
            total_amount REAL NOT NULL    -- Total amount for the whole period
        );
        """
    )
    conn.commit()


def populate_benefit_payments(conn: sqlite3.Connection):
    """Insert the synthetic data that is necessary to answer the question."""
    rows = [
        # region, label, start, end, total
        ("u.s.", "2019", 2019, 2019, 165.5),
        ("u.s.", "2020", 2020, 2020, 152.4),
        ("u.s.", "2021", 2021, 2021, 157.0),
        ("u.s.", "2022", 2022, 2022, 163.7),
        ("u.s.", "2023", 2023, 2023, 167.9),
        ("u.s.", "2024-2028", 2024, 2028, 900.2),
        ("international", "2019", 2019, 2019, 52.8),
        ("international", "2020", 2020, 2020, 53.9),
        ("international", "2021", 2021, 2021, 55.6),
        ("international", "2022", 2022, 2022, 56.0),
        ("international", "2023", 2023, 2023, 60.6),
        ("international", "2024-2028", 2024, 2028, 336.8),
    ]

    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO benefit_payments (region, period_label, start_year, end_year, total_amount)
        VALUES (?, ?, ?, ?, ?)
        """,
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite DB for benefit payments")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)

    conn = create_connection(args.output)
    try:
        create_tables(conn)
        populate_benefit_payments(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
