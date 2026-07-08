import argparse
import sqlite3
from pathlib import Path

"""
Synthetic Database Generator (basic version)
-------------------------------------------
This script creates the minimal SQLite database required to answer the sample
financial question:
    "What is the average of intangible assets from 2011-2012, in thousands?"

Schema
======
Table: intangible_assets
    year                INTEGER PRIMARY KEY
    amount_thousands    INTEGER  -- value already expressed in thousands

Only two rows (2011 and 2012) are populated because they are the only figures
needed to compute the requested average.  Additional complexity will be added
in the augmented generator later in the pipeline.
"""

def create_schema(conn: sqlite3.Connection):
    """Create the database schema."""
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS intangible_assets (
            year INTEGER PRIMARY KEY,
            amount_thousands INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_initial_data(conn: sqlite3.Connection):
    """Insert the two required rows for 2011 and 2012 totals."""
    data = [
        (2011, 218_883),  # 2011 total intangible assets (in thousands)
        (2012, 204_866),  # 2012 total intangible assets (in thousands)
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO intangible_assets (year, amount_thousands) VALUES (?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the task.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored.")
    args = parser.parse_args()

    # Ensure parent directory exists
    db_path = Path(args.output)
    if not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    # Connect (this will create the file if it does not exist)
    conn = sqlite3.connect(str(db_path))

    try:
        create_schema(conn)
        populate_initial_data(conn)
        print(f"Synthetic database created at {db_path.resolve()}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
