import argparse
import sqlite3
from pathlib import Path

"""
This script builds a tiny synthetic SQLite database that is *just sufficient*
for answering the question:
    "What is the income to capital ratio for Bermuda subsidiaries in 2009?"

We model the minimum structure that still resembles a real‐world finance DB:
    subsidiary_financials(
        id                INTEGER PRIMARY KEY,
        subsidiary_region TEXT,          -- e.g. "Bermuda", "US", etc.
        fiscal_year       INTEGER,
        statutory_capital_surplus REAL,  -- in millions USD
        statutory_net_income      REAL   -- in millions USD
    )

Only a handful of rows are inserted; more complexity will be added in the
augmented generator later.
"""

def build_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if we are rebuilding
    cur.execute("DROP TABLE IF EXISTS subsidiary_financials")

    # Create the minimal table
    cur.execute(
        """
        CREATE TABLE subsidiary_financials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subsidiary_region TEXT NOT NULL,
            fiscal_year INTEGER NOT NULL,
            statutory_capital_surplus REAL NOT NULL,  -- in millions USD
            statutory_net_income REAL NOT NULL        -- in millions USD
        )
        """
    )

    # Insert the Bermuda subsidiaries data for 2007-2009 (values from scenario)
    sample_rows = [
        ("Bermuda", 2009, 9299.0, 2472.0),
        ("Bermuda", 2008, 6205.0, 2196.0),
        ("Bermuda", 2007, 8579.0, 1535.0),
    ]

    cur.executemany(
        """
        INSERT INTO subsidiary_financials
            (subsidiary_region, fiscal_year, statutory_capital_surplus, statutory_net_income)
        VALUES (?, ?, ?, ?)
        """,
        sample_rows,
    )

    # Commit and close
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite DB will be stored.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Make sure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    build_database(db_path)
    print(f"Synthetic database created at {db_path}")


if __name__ == "__main__":
    main()