import argparse
import sqlite3
from pathlib import Path

"""
This script builds a minimal SQLite database that contains the information
required to answer the question: "what is the growth rate in net revenue in 2008?".

Schema
------
Table: net_revenue
    year                INTEGER PRIMARY KEY
    amount_million      REAL            -- Net revenue for the given year, in millions of dollars

Only the two years that are strictly necessary for the calculation are populated.
If you would like to inspect the resulting database you can open the generated
file with any SQLite browser.
"""

def build_db(db_path: Path):
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        # Fresh start – drop the table if it already exists
        cur.execute("DROP TABLE IF EXISTS net_revenue;")
        # Create schema
        cur.execute(
            """
            CREATE TABLE net_revenue (
                year INTEGER PRIMARY KEY,
                amount_million REAL
            );
            """
        )
        # Insert the two relevant rows
        rows = [
            (2007, 991.1),
            (2008, 959.2),
        ]
        cur.executemany(
            "INSERT INTO net_revenue (year, amount_million) VALUES (?, ?);",
            rows,
        )
        conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database should be written.",
    )
    args = parser.parse_args()

    build_db(Path(args.output))


if __name__ == "__main__":
    main()