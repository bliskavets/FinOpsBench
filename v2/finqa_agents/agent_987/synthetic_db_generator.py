import argparse
import sqlite3
from pathlib import Path

"""
This script creates a synthetic SQLite database that contains exactly the
information needed to answer the question:

    "What is the debt-to-equity ratio in 2018?"

We only need two figures from the 10-% sensitivity table: the 2018 values for
Debt and Equity.  To keep the schema realistic yet minimal, we model the table
as a generic market-risk table with the following columns:

    market_risk_10pct (
        id               INTEGER PRIMARY KEY AUTOINCREMENT,
        asset_category   TEXT,          -- e.g. 'Equity', 'Debt', 'Total'
        year             INTEGER,       -- calendar year, e.g. 2018
        amount_millions  REAL           -- value in millions of USD
    )

The generator can easily be expanded later (for the augmented version), but at
this stage we only populate the precise rows required plus their 2017
counterparts to make the dataset look plausible.
"""

def create_database(path: str):
    # Ensure parent directory exists
    Path(path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS market_risk_10pct (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_category TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount_millions REAL NOT NULL
        )
        """
    )

    # Clean any pre-existing data for deterministic behaviour
    cur.execute("DELETE FROM market_risk_10pct")

    # Insert rows for 2017 and 2018 (values taken from scenario)
    data_rows = [
        ("Equity", 2018, 1923.0),
        ("Debt",   2018, 1890.0),
        ("Total",  2018, 3813.0),
        ("Equity", 2017, 2096.0),
        ("Debt",   2017, 1606.0),
        ("Total",  2017, 3702.0),
    ]

    cur.executemany(
        "INSERT INTO market_risk_10pct (asset_category, year, amount_millions) VALUES (?, ?, ?)",
        data_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic_finance.db containing market risk data.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
