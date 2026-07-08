import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py
------------------------
This script builds a very small SQLite database that contains exactly the
financial information required to answer the question:
    "what was the increase in the interest expenses during 2017 and 2018?"

Schema (v1 – non-augmented):
    Table: interest_financials
        year INTEGER PRIMARY KEY
        interest_incurred REAL           -- $ millions
        capitalized_interest REAL        -- $ millions
        interest_expense REAL            -- $ millions (interest_incurred – capitalized_interest)

Only three rows are populated (2016-2018).  The additional columns are present
so that more elaborate reasoning paths can be introduced later in the augmented
version, while still making the percentage change in interest_expense easily
computable.
"""

def build_database(db_path: Path):
    # Remove existing db if any (clean build)
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE interest_financials (
            year INTEGER PRIMARY KEY,
            interest_incurred REAL,
            capitalized_interest REAL,
            interest_expense REAL
        );
        """
    )

    # Populate rows
    data = [
        # year, interest_incurred, capitalized_interest, interest_expense
        (2016, 147.9, 32.7, 115.2),
        (2017, 139.6, 19.0, 120.6),
        (2018, 150.0, 19.5, 130.5),
    ]
    cur.executemany(
        "INSERT INTO interest_financials VALUES (?, ?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
