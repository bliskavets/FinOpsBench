import argparse
import sqlite3
import os

"""
This script creates a minimal SQLite database that contains exactly the
information required to answer the question:
"What is the percentage change in the weighted average grant-date fair value
of share awards from 2006 to 2007?"

Table created
-------------
share_award_fair_values
    year        INTEGER PRIMARY KEY
    fair_value  REAL      -- weighted average grant-date fair value for that year

Only the two rows that are strictly necessary for the calculation are
inserted.  More complexity will be introduced in the augmented version of the
database later in the pipeline.
"""

def build_database(db_path: str):
    # Ensure the directory for the DB exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it already exists (idempotent generation)
    cur.execute("DROP TABLE IF EXISTS share_award_fair_values;")

    # Create table
    cur.execute(
        """
        CREATE TABLE share_award_fair_values (
            year INTEGER PRIMARY KEY,
            fair_value REAL
        );
        """
    )

    # Insert the known fair values for 2006 and 2007
    data = [
        (2006, 36.0),  # 2006 weighted average grant-date fair value ($)
        (2007, 45.0),  # 2007 weighted average grant-date fair value ($)
    ]
    cur.executemany(
        "INSERT INTO share_award_fair_values (year, fair_value) VALUES (?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
