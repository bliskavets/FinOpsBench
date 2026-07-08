import argparse
import sqlite3
from pathlib import Path

def create_database(db_path: Path):
    """Create the SQLite database and populate it with the minimal data
    required to answer the question (average segment net sales 2006-2008).
    """

    # Connect (will create the file if it does not exist)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Create schema -----------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segment_financials (
            year INTEGER PRIMARY KEY,
            net_sales_millions INTEGER -- stored in millions of dollars
        );
        """
    )

    # 2. Populate with the three years of data -----------------------------------------
    data = [
        (2006, 9164),  # $ 9,164 million
        (2007, 10014), # $ 10,014 million
        (2008, 10086), # $ 10,086 million
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO segment_financials (year, net_sales_millions) VALUES (?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists when a nested path is provided
    db_path.parent.mkdir(parents=True, exist_ok=True)

    create_database(db_path)


if __name__ == "__main__":
    main()
