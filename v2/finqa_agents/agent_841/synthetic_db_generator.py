import argparse
import sqlite3
import os
from datetime import date

"""
synthetic_db_generator.py
------------------------
Creates a *minimal* SQLite database that contains just enough information to
answer the question:
    "What is the percentage change in the balance of the outstanding
     commercial papers from 2007 to 2008?"

Schema
======
commercial_paper_outstanding
    id              INTEGER PRIMARY KEY
    report_date     TEXT ISO date (YYYY-MM-DD)
    balance_billion REAL    -- balance outstanding at that date, in billions

Two rows are inserted corresponding to the figures that appear in the source
scenario:
    2007-12-31 → 2.36 (billion)
    2008-12-31 → 2.59 (billion)

The script is intentionally small: later augmentation stages will enrich the
schema and add distractor data.
"""

def generate_database(path: str):
    # Remove pre-existing file so that repeated runs start fresh
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # 1. Create schema
    cur.execute(
        """
        CREATE TABLE commercial_paper_outstanding (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            report_date     TEXT NOT NULL,           -- ISO YYYY-MM-DD
            balance_billion REAL NOT NULL            -- Balance in billions
        );
        """
    )

    # 2. Insert the two crucial rows
    data = [
        ("2007-12-31", 2.36),
        ("2008-12-31", 2.59),
    ]
    cur.executemany(
        "INSERT INTO commercial_paper_outstanding (report_date, balance_billion) VALUES (?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    generate_database(args.output)


if __name__ == "__main__":
    main()