import argparse
import sqlite3
import os

"""
This script creates a minimal SQLite database that contains just enough
information to answer the question:
    "what is the percentage change in total assets from 2016 to 2017?"

For the purposes of our synthetic set-up, the figures required can be taken
from the row labelled "total deposits" in the source table.  We therefore
store those two yearly values (in millions) in a table called
`balance_overview`.  Additional, irrelevant rows will be introduced later in
the augmented generator – here we keep the schema as small as possible so the
focus stays on end-to-end wiring.
"""

def build_db(db_path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(db_path), exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # Drop table if it exists so reruns start cleanly
        cur.execute("DROP TABLE IF EXISTS balance_overview")

        # Create table.  We store amounts in millions (floating point).
        cur.execute(
            """
            CREATE TABLE balance_overview (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                year INTEGER NOT NULL,
                metric TEXT NOT NULL,   -- e.g. 'total_deposits'
                amount_millions REAL NOT NULL
            )
            """
        )

        # Insert the two rows we actually need
        rows = [
            (2016, "total_deposits", 187_163.0),
            (2017, "total_deposits", 184_896.0),
        ]
        cur.executemany(
            "INSERT INTO balance_overview (year, metric, amount_millions) VALUES (?,?,?)",
            rows,
        )
        conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite database will be stored.",
    )
    args = parser.parse_args()

    build_db(args.output)
    print(f"Synthetic finance database has been created at {args.output}")


if __name__ == "__main__":
    main()
