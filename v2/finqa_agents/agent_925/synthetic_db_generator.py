import argparse
import sqlite3
from pathlib import Path

"""
This script generates a very small sqlite database that
contains just enough information to compute the percentage
change between cost and fair-value for held-to-maturity
securities on 2009-01-30.  It intentionally keeps the schema
simple at this stage – it will be enriched in the augmented
version of the environment.

Database file (default): synthetic_finance.db
Schema:
    held_to_maturity_securities
        id              INTEGER PRIMARY KEY
        as_of_date      TEXT         -- ISO date, e.g. 2009-01-30
        cost_millions   REAL         -- value at cost (in millions USD)
        fair_millions   REAL         -- value at fair value (in millions USD)
"""

def generate_db(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Create table -----------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS held_to_maturity_securities (
            id INTEGER PRIMARY KEY,
            as_of_date TEXT NOT NULL,
            cost_millions REAL NOT NULL,
            fair_millions REAL NOT NULL
        );
        """
    )

    # 2. Populate with the single row needed for the downstream task ------
    # Values taken from the scenario description
    cur.execute(
        """
        INSERT INTO held_to_maturity_securities (as_of_date, cost_millions, fair_millions)
        VALUES (?, ?, ?)
        """,
        (
            "2009-01-30",  # as_of_date
            31.4,          # cost in millions
            28.9           # fair value in millions
        ),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated sqlite database should be stored",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists
    if not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    generate_db(db_path)


if __name__ == "__main__":
    main()
