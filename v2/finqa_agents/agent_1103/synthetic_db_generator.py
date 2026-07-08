import argparse
import sqlite3
import os


def create_financials_table(conn):
    """Create the table that holds the basic financial information we need."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS electronic_systems_financials (
            year INTEGER PRIMARY KEY,
            net_sales INTEGER NOT NULL,          -- in millions USD
            operating_profit INTEGER NOT NULL    -- in millions USD
        );
        """
    )
    conn.commit()


def populate_financials_table(conn):
    """Insert the synthetic rows that are required for the task."""
    data = [
        (2010, 14363, 1712),
        (2009, 13532, 1660),
        (2008, 12803, 1583),
    ]

    # Use INSERT OR REPLACE so that running the generator twice will not crash
    conn.executemany(
        "INSERT OR REPLACE INTO electronic_systems_financials (year, net_sales, operating_profit) VALUES (?, ?, ?);",
        data,
    )
    conn.commit()


def generate_database(output_path: str):
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    conn = sqlite3.connect(output_path)
    try:
        create_financials_table(conn)
        populate_financials_table(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic finance database for the Electronic Systems scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    generate_database(args.output)


if __name__ == "__main__":
    main()
