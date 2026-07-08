#!/usr/bin/env python3
"""
synthetic_db_generator.py

Creates a minimal SQLite database that contains the data necessary to
answer the question:
    "What is the total value of non-vested shares as of May 31, 2009 (in millions)?"

Schema
======
Table: restricted_stock_awards
---------------------------------------------
| id INTEGER PRIMARY KEY                    |
| entry_label TEXT  -- e.g. "non-vested"     |
| ref_date TEXT   -- canonical ISO date      |
| share_awards_thousands INTEGER            |
| weighted_avg_grant_fair_value REAL        |

For this first (non-augmented) version we store only the rows that are
required to solve the task.  Additional distractor data will be added in
`synthetic_db_generator_augmented.py`.
"""
import argparse
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = "synthetic_finance.db"

ROWS = [
    # Only the necessary row to compute the answer.
    # share_awards_thousands is taken directly from the scenario table (in thousands)
    # weighted_avg_grant_fair_value is in plain USD dollars per share
    (
        1,  # id
        "non-vested",  # entry_label
        "2009-05-31",  # ref_date in ISO format
        762,  # share_awards_thousands
        42.0,  # weighted_avg_grant_fair_value
    ),
]

def build_database(db_path: Path):
    # Remove old file if exists for idempotency in local tests
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE restricted_stock_awards (
            id INTEGER PRIMARY KEY,
            entry_label TEXT NOT NULL,
            ref_date TEXT NOT NULL,
            share_awards_thousands INTEGER NOT NULL,
            weighted_avg_grant_fair_value REAL NOT NULL
        )
        """
    )

    # Insert data rows
    cur.executemany(
        """
        INSERT INTO restricted_stock_awards (
            id, entry_label, ref_date, share_awards_thousands, weighted_avg_grant_fair_value
        ) VALUES (?, ?, ?, ?, ?)""",
        ROWS,
    )

    conn.commit()
    conn.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for restricted stock awards task.")
    parser.add_argument("--output", default=DEFAULT_DB_PATH, help="Path where the SQLite DB will be written.")
    args = parser.parse_args(argv)

    db_path = Path(args.output)
    build_database(db_path)


if __name__ == "__main__":
    main()
