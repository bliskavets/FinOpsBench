import argparse
import sqlite3
import os

"""
This script generates a very small SQLite database that contains exactly the
information required to answer the question:
"In 2010 what was the percent of the new cases as part of the total?"

Schema (one table):
    asbestos_case_stats
        year                INTEGER  -- calendar year
        metric              TEXT     -- e.g. 'new_cases_filed', 'total_cases'
        value               INTEGER  -- integer value of the metric

Two rows are inserted for 2010 so that the ratio can be calculated later:
    (2010, 'new_cases_filed', 41)
    (2010, 'total_cases', 499)

The script can be executed as follows:
    python synthetic_db_generator.py --output synthetic_finance.db
"""

TABLE_SQL = """
CREATE TABLE IF NOT EXISTS asbestos_case_stats (
    year    INTEGER NOT NULL,
    metric  TEXT    NOT NULL,
    value   INTEGER NOT NULL,
    PRIMARY KEY (year, metric)
);
"""

DATA_2010 = [
    (2010, 'new_cases_filed', 41),
    (2010, 'total_cases', 499)
]

def create_database(db_path: str):
    # Ensure we start with a clean file
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(TABLE_SQL)
        cursor.executemany(
            "INSERT INTO asbestos_case_stats (year, metric, value) VALUES (?, ?, ?);",
            DATA_2010
        )
        conn.commit()
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite DB for asbestos case question.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Output SQLite database file path")
    args = parser.parse_args()

    create_database(args.output)
    print(f"Synthetic database generated at {args.output}")


if __name__ == "__main__":
    main()
