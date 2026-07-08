import argparse
import sqlite3

"""
Synthetic Database Generator
---------------------------
This script builds a minimal SQLite database that contains exactly the
financial data required to answer the question:

    "By what percentage did asset retirement obligations increase from 2008 to 2009?"

The database contains one table – `asset_retirement_obligations` – with the
columns:
    • year  – integer (primary key)
    • value_million – real (obligation amount expressed in millions of USD)

Only the two years relevant to the question are inserted.  Keeping the schema
small at this step allows us to focus on the core logic; additional complexity
will be introduced in the augmented version later in the pipeline.
"""

def create_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS asset_retirement_obligations (
            year INTEGER PRIMARY KEY,
            value_million REAL NOT NULL
        );
        """
    )

    # Insert the values for 2008 and 2009
    obligations = [
        (2008, 965.0),   # $965 million in 2008
        (2009, 1102.0)   # $1,102 million in 2009
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO asset_retirement_obligations (year, value_million) VALUES (?, ?);",
        obligations,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the scenario")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
