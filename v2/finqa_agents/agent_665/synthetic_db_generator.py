import argparse
import os
import sqlite3


def build_db(db_path: str):
    """Create a tiny SQLite database that stores segment income by fiscal year.

    Only the information required to answer the question is inserted.  
    Columns:
        year            INTEGER – fiscal year (e.g. 2016)
        segment_income  REAL    – segment income in millions of dollars
    """
    # If the file already exists, start fresh so consecutive runs are idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Core table needed for the task
    cur.execute(
        """
        CREATE TABLE financials (
            year            INTEGER PRIMARY KEY,
            segment_income  REAL
        );
        """
    )

    # Insert exactly the rows needed to answer the question
    data = [
        (2016, 1226.2),
        (2017, 1193.5),
        (2018, 1685.0),
    ]
    cur.executemany("INSERT INTO financials (year, segment_income) VALUES (?, ?);", data)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    build_db(args.output)
    print(f"Synthetic database created at {args.output}")