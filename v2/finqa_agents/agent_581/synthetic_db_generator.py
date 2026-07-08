import argparse
import sqlite3
from pathlib import Path

"""
This generator creates the minimal SQLite database required to answer the
question: "what is the net income margin for 2015?".

To compute the margin an agent (or the reference solution) will need:
1. Net sales for 2015.
2. Net earnings for 2015.

Those two figures are stored in a single table called `financials` with the
following columns:
    year            INTEGER     Primary key year (e.g., 2015)
    net_sales       REAL        Net sales in millions USD
    net_earnings    REAL        Net earnings in millions USD

Only the necessary rows for 2014 and 2015 are inserted, mirroring the figures
from the scenario description.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

# Values reproduced from the scenario table (amounts are already cleaned of
# currency symbols and commas and expressed in millions where appropriate).
FINANCIAL_DATA = [
    # year, net_sales, net_earnings
    (2015, 45366.0, 3534.0),
    (2014, 47369.0, 3475.0),
]


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financials (
            year INTEGER PRIMARY KEY,
            net_sales REAL NOT NULL,
            net_earnings REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO financials (year, net_sales, net_earnings) VALUES (?,?,?);",
        FINANCIAL_DATA,
    )
    conn.commit()


def generate_database(output_path: str):
    # Ensure parent directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    # Remove existing DB if present for a clean build
    if Path(output_path).exists():
        Path(output_path).unlink()

    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument("--output", default=DEFAULT_DB_PATH, help="Path to output SQLite database file")
    args = parser.parse_args()

    generate_database(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
