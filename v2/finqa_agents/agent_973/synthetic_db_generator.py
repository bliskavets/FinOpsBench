import argparse
import os
import sqlite3
from datetime import datetime

"""Synthetic database generator for the retirement-plans scenario.

The database is kept intentionally small – it ONLY contains the data that are
necessary (plus a few distracting rows) to compute the requested percentage
change for the total expense related to the defined benefit pension and other
retirement plans for certain non-U.S. employees between fiscal 2009 and 2010.
"""

def generate_db(db_path: str):
    # Remove old db if it exists to start with a clean slate
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Core table modelling expenses for different retirement plan categories
    cur.execute(
        """
        CREATE TABLE retirement_plan_expenses (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year     INTEGER NOT NULL,
            plan_category   TEXT NOT NULL,   -- e.g. "defined benefit", "defined contribution"
            region          TEXT NOT NULL,   -- e.g. "US", "Non-US"
            amount_million  REAL NOT NULL,  -- stored in millions of USD
            created_at      TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    # Insert the key rows that the correct answer depends upon
    rows = [
        # plan_category, region, fiscal_year, amount_million
        (2008, "defined contribution", "US", 22.6),
        (2009, "defined contribution", "US", 21.5),
        (2010, "defined contribution", "US", 20.5),

        (2008, "defined benefit", "Non-US", 13.9),
        (2009, "defined benefit", "Non-US", 10.9),
        (2010, "defined benefit", "Non-US", 11.7),

        # Distractor rows (noise)
        (2009, "defined benefit", "US", 48.3),
        (2010, "defined benefit", "US", 49.1),
        (2009, "other retirement plan", "Non-US", 5.2),
        (2010, "other retirement plan", "Non-US", 5.4),
    ]

    cur.executemany(
        """
        INSERT INTO retirement_plan_expenses (fiscal_year, plan_category, region, amount_million)
        VALUES (?, ?, ?, ?)
        """,
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for retirement plan scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where SQLite DB should be written.")
    args = parser.parse_args()

    start = datetime.utcnow()
    generate_db(args.output)
    end = datetime.utcnow()
    print(f"Synthetic DB generated at {args.output} (took {(end - start).total_seconds():.2f}s)")


if __name__ == "__main__":
    main()
