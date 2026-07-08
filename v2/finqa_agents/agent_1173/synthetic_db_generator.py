import argparse
import sqlite3
import os

"""
This script generates a minimal synthetic SQLite database that is sufficient to
answer the question:
    "In 2003 what was the ratio of the investor services to treasury services revenues?"

Schema (minimal):
    BusinessUnitRevenue(
        year INTEGER,
        business_unit TEXT,
        revenue REAL,      -- revenue expressed in millions USD
        PRIMARY KEY (year, business_unit)
    )
The database will contain at least two rows for the year 2003:
    (2003, 'Treasury Services', 1927)
    (2003, 'Investor Services', 1449)
You can extend this table in later augmented steps to increase complexity.
"""

def generate_database(db_path: str):
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it exists to make the script idempotent
    cur.execute("DROP TABLE IF EXISTS BusinessUnitRevenue;")

    # Create the table
    cur.execute(
        """
        CREATE TABLE BusinessUnitRevenue (
            year INTEGER NOT NULL,
            business_unit TEXT NOT NULL,
            revenue REAL NOT NULL,           -- revenue in millions USD
            PRIMARY KEY (year, business_unit)
        );
        """
    )

    # Insert minimal required rows for 2003
    data_rows = [
        (2003, 'Treasury Services', 1927.0),
        (2003, 'Investor Services', 1449.0),
    ]

    cur.executemany(
        "INSERT INTO BusinessUnitRevenue (year, business_unit, revenue) VALUES (?, ?, ?);",
        data_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite database for financial scenario."
    )
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    generate_database(args.output)


if __name__ == "__main__":
    main()
