import argparse
import sqlite3
from datetime import date


def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema required for this scenario."""
    cursor = conn.cursor()
    # A table that stores how much of cash & equivalents held by foreign subsidiaries on specific fiscal year-end dates
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS foreign_cash_holdings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_date TEXT NOT NULL, -- ISO date string yyyy-mm-dd
            amount_billion REAL NOT NULL -- Dollar amount in billions
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Insert only the rows needed to answer the question (plus a decoy row for complexity)."""
    cursor = conn.cursor()

    data = [
        ("2008-09-27", 11.3),  # As of Sept 27, 2008
        ("2007-09-29", 6.5),   # As of Sept 29, 2007
        # Decoy: An earlier fiscal year to mislead simplistic approaches
        ("2006-09-30", 3.2),
    ]

    cursor.executemany(
        "INSERT INTO foreign_cash_holdings (report_date, amount_billion) VALUES (?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic sqlite database for finance scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be stored.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)

    create_schema(conn)
    seed_data(conn)

    conn.close()


if __name__ == "__main__":
    main()