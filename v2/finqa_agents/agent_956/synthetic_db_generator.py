import argparse
import sqlite3

"""
Synthetic Database Generator
---------------------------
This script creates a **minimal** SQLite database that is sufficient to derive the
answer to the question:
    "What was the increase in industrial packaging sales between 2007 and 2008?"

Schema (v1 – simple):
    industrial_packaging_financials
        year                INTEGER  -- Calendar year
        sales_in_millions    INTEGER  -- Net sales for the year (USD millions)
        operating_profit     INTEGER  -- Operating profit for the year (USD millions)

Only three rows (2007-2009) are inserted, exactly matching the figures that
appear in the source scenario.  The database is intentionally small at this
stage; an augmented, more complex schema will be produced later in
`synthetic_db_generator_augmented.py`.
"""

def create_database(path: str) -> None:
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop table if it already exists so the script is idempotent
    cur.execute("DROP TABLE IF EXISTS industrial_packaging_financials")

    # Create table
    cur.execute(
        """
        CREATE TABLE industrial_packaging_financials (
            year INTEGER PRIMARY KEY,
            sales_in_millions INTEGER NOT NULL,
            operating_profit INTEGER NOT NULL
        )
        """
    )

    # Insert the minimal data required for the task
    data = [
        (2007, 5245, 374),
        (2008, 7690, 390),
        (2009, 8890, 761),
    ]

    cur.executemany(
        "INSERT INTO industrial_packaging_financials (year, sales_in_millions, operating_profit) VALUES (?, ?, ?)",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for industrial packaging example")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite database to create")
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()