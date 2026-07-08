import argparse
import sqlite3
from pathlib import Path

"""
This script generates a **minimal** SQLite database that contains just enough
information to compute the increase in the U.S. retiree health-care cost trend
rate “for next year” between 2016 and 2017.

Schema (very small, on purpose):
---------------------------------------------------------
TrendRates(
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    year       INTEGER  NOT NULL,   -- calendar year the rate pertains to
    rate_type  TEXT     NOT NULL,   -- e.g., "next_year", "ultimate", etc.
    value      REAL     NOT NULL    -- stored as a numeric value (percentage)
)
---------------------------------------------------------
Only two rows are strictly necessary for this stage, but we also populate a few
additional rows so that the table resembles a realistic excerpt from a larger
financial database.
"""

def generate_database(db_path: Path) -> None:
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    c = conn.cursor()

    # Create the main table
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS TrendRates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            rate_type TEXT NOT NULL,
            value REAL NOT NULL
        );
        """
    )

    # Clear existing data to make the generator idempotent
    c.execute("DELETE FROM TrendRates;")

    # Insert the rates extracted from the 10-K snippet
    rows = [
        # Assumed health-care cost trend rate for *next year*
        (2017, "next_year", 7.50),
        (2016, "next_year", 6.75),
        # Ultimate trend rate (not required for the question but realistic)
        (2017, "ultimate", 5.00),
        (2016, "ultimate", 5.00),
        # Year ultimate rate is reached (store as numeric even if it is a year)
        (2017, "ultimate_reach_year", 2028),
        (2016, "ultimate_reach_year", 2024),
    ]

    c.executemany(
        "INSERT INTO TrendRates (year, rate_type, value) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be stored.",
    )
    args = parser.parse_args()

    generate_database(Path(args.output))


if __name__ == "__main__":
    main()
