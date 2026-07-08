import argparse
import sqlite3
import os

"""
Synthetic database generator for the initial (non-augmented) environment.
It creates a lightweight SQLite database that contains exactly the
information required to compute the answer:
     removal costs recovered through rates for 2015
     total regulatory liabilities for 2015
along with several other liability categories for completeness.
The schema is intentionally minimal at this stage; complexity will be
added in the augmented version.
"""

def create_schema(conn):
    cur = conn.cursor()
    # One table holding the liability categories per year.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS regulatory_liabilities (
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            amount REAL NOT NULL,
            PRIMARY KEY (year, category)
        );
        """
    )
    conn.commit()


def populate_data(conn):
    data = [
        # 2015 figures
        (2015, 'removal costs recovered through rates', 311.0),
        (2015, 'pension and other postretirement benefit balancing accounts', 59.0),
        (2015, 'other', 32.0),
        (2015, 'total regulatory liabilities', 402.0),
        # 2014 figures (not needed for the answer but included for realism)
        (2014, 'removal costs recovered through rates', 301.0),
        (2014, 'pension and other postretirement benefit balancing accounts', 54.0),
        (2014, 'other', 37.0),
        (2014, 'total regulatory liabilities', 392.0),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO regulatory_liabilities (year, category, amount) VALUES (?,?,?);",
        data,
    )
    conn.commit()


def main(db_path):
    # Ensure containing directory exists
    os.makedirs(os.path.dirname(db_path) or '.', exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to sqlite database to create")
    args = parser.parse_args()
    main(args.output)
