import argparse
import sqlite3
import os

"""
This generator builds the minimal database necessary to answer the question:
"What is the percentage increase in obligation for the mrrp from 2011 to 2012?"

Schema (minimal version):
    obligations(
        plan_name TEXT,
        year INTEGER,
        amount_millions REAL,
        PRIMARY KEY(plan_name, year)
    )

Only the rows that are strictly necessary for the computation are inserted.
"""

def build_db(db_path: str):
    # Remove existing DB if present to guarantee idempotency when re-running the generator
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE obligations (
            plan_name TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount_millions REAL NOT NULL,
            PRIMARY KEY (plan_name, year)
        )
        """
    )

    # Insert the two relevant rows for the MRRP plan
    data = [
        ("mrrp", 2011, 21.6),
        ("mrrp", 2012, 22.7),
    ]
    cur.executemany("INSERT INTO obligations VALUES (?,?,?)", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be created")
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
