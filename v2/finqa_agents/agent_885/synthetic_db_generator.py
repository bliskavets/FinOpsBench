import argparse
import sqlite3
import os

"""
This script builds a SMALL synthetic SQLite database that
contains exactly the information required to answer the
question "what is the average yearly amortization expense related to
purchased technology?".

The answer can be derived in one hop:
 1. Look-up the weighted average useful life (in years)
    for the "purchased technology" intangible asset class.
 2. Compute 1 / useful_life * 100 to get the straight-line
    amortisation percentage.

The database therefore needs only one table with the mapping
from intangible-asset category to its weighted-average useful
life.

The augmented version produced in later steps will grow the
schema.  For now we create the minimal schema required for
correctness & reproducibility.
"""

def build_database(db_path: str) -> None:
    # Remove an existing DB so the script is idempotent when re-run
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Single table for intangible asset weighted average useful lives
    cur.execute(
        """
        CREATE TABLE intangible_asset_useful_life (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_name TEXT NOT NULL UNIQUE,
            useful_life_years REAL NOT NULL
        );
        """
    )

    # Populate with exactly the rows that appear in the narrative
    data = [
        ("purchased technology", 6),
        ("customer contracts and relationships", 9),
        ("trademarks", 9),
        ("acquired rights to use technology", 10),
        ("backlog", 2),
        ("other intangibles", 4)
    ]

    cur.executemany(
        "INSERT INTO intangible_asset_useful_life (asset_name, useful_life_years) VALUES (?, ?);",
        data,
    )
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB needed for amortization question")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    build_database(args.output)


if __name__ == "__main__":
    main()
