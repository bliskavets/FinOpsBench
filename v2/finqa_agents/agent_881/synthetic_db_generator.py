import argparse
import sqlite3
from pathlib import Path

"""
This script builds a tiny SQLite database that is *just sufficient* for computing
401(k) contribution percentage changes between years.  It purposefully keeps the
schema minimal for step-2; complexity will be added in the augmented version.

Table created
-------------
retirement_contributions
    year INTEGER PRIMARY KEY
    contribution INTEGER  -- dollar amount contributed for that year

Rows inserted
-------------
Year | Contribution ($)
2000 | 1,593,000
2001 | 1,540,000
2002 |   979,000
"""

def build_db(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists to allow idempotent runs
    cur.execute("DROP TABLE IF EXISTS retirement_contributions")

    cur.execute(
        """
        CREATE TABLE retirement_contributions (
            year INTEGER PRIMARY KEY,
            contribution INTEGER NOT NULL
        )
        """
    )

    # Insert the contributions for the relevant years
    contributions = [
        (2000, 1593000),
        (2001, 1540000),
        (2002, 979000),
    ]
    cur.executemany(
        "INSERT INTO retirement_contributions (year, contribution) VALUES (?, ?)",
        contributions,
    )

    conn.commit()
    conn.close()


def parse_args():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    build_db(Path(args.output))
