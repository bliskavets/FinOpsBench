import argparse
import sqlite3
import os

# Data extracted from the scenario’s table
DATA = [
    # (index_name, date, value)
    ("Cadence Design Systems Inc.", "2009-01-03", 100.00),
    ("Cadence Design Systems Inc.", "2010-01-02", 155.99),
    ("Cadence Design Systems Inc.", "2011-01-01", 215.10),
    ("Cadence Design Systems Inc.", "2011-12-31", 270.83),
    ("Cadence Design Systems Inc.", "2012-12-29", 350.00),

    ("NASDAQ Composite", "2009-01-03", 100.00),
    ("NASDAQ Composite", "2010-01-02", 139.32),
    ("NASDAQ Composite", "2011-01-01", 164.84),
    ("NASDAQ Composite", "2011-12-31", 167.06),
    ("NASDAQ Composite", "2012-12-29", 187.66),

    ("S&P 400 Information Technology", "2009-01-03", 100.00),
    ("S&P 400 Information Technology", "2010-01-02", 151.58),
    ("S&P 400 Information Technology", "2011-01-01", 198.02),
    ("S&P 400 Information Technology", "2011-12-31", 174.88),
    ("S&P 400 Information Technology", "2012-12-29", 201.26),
]

def build_db(db_path: str):
    """Create the SQLite database and populate it with synthetic data."""
    # Remove existing db so script is idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Simple schema for storing the index values by date
    cur.execute(
        """
        CREATE TABLE index_returns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            index_name TEXT NOT NULL,
            date TEXT NOT NULL,          -- ISO date string YYYY-MM-DD
            value REAL NOT NULL          -- Indexed value starting from 100 on 2009-01-03
        );
        """
    )

    # Insert the synthetic rows
    cur.executemany(
        "INSERT INTO index_returns (index_name, date, value) VALUES (?, ?, ?);",
        DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be created.")
    args = parser.parse_args()

    build_db(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()