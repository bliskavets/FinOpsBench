import argparse
import sqlite3

# Synthetic database generator for the JPMorgan derivative receivables ratings profile
# The script creates a SQLite DB with one table that stores the exposure (net of all collateral)
# for each rating category for both 2014 and 2013.  Only the data required to answer the
# target question are inserted, but other rows are also included to make the dataset look realistic.

DATA = [
    ("aaa/aaa to aa-/aa3", 2014, 19202),
    ("aaa/aaa to aa-/aa3", 2013, 12953),
    ("a+/a1 to a-/a3", 2014, 13940),
    ("a+/a1 to a-/a3", 2013, 12930),
    ("bbb+/baa1 to bbb-/baa3", 2014, 19008),
    ("bbb+/baa1 to bbb-/baa3", 2013, 15220),
    ("bb+/ba1 to b-/b3", 2014, 6384),
    ("bb+/ba1 to b-/b3", 2013, 6806),
    ("ccc+/caa1 and below", 2014, 837),
    ("ccc+/caa1 and below", 2013, 3415),
    ("total", 2014, 59371),
    ("total", 2013, 51324),
]

def create_db(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS rating_exposures (
            rating_category TEXT,
            year INTEGER,
            exposure REAL,
            PRIMARY KEY (rating_category, year)
        );
        """
    )

    # Insert data
    cur.executemany(
        "INSERT OR REPLACE INTO rating_exposures (rating_category, year, exposure) VALUES (?, ?, ?);",
        DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite DB for derivative receivables question.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved.")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
