import argparse
import sqlite3

"""
This script creates a minimal SQLite database that holds the data
necessary to answer the question:
"What was the difference in total impact between 2014 and 2015, in millions?"

We only need the total impact values for each year, so the database contains
one table – total_impact – with two columns:
    year   INTEGER PRIMARY KEY
    impact INTEGER   -- stored in millions

For completeness we also store the 2016 figure even though it is not required
for the answer. Adding it now makes it easier to extend the DB in the
augmented version.
"""

def build_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS total_impact (
            year   INTEGER PRIMARY KEY,
            impact INTEGER
        );
        """
    )

    # Insert the relevant records (values are in millions)
    data = [
        (2014, 107),
        (2015, 106),
        (2016, 129),
    ]
    cur.executemany("INSERT OR REPLACE INTO total_impact (year, impact) VALUES (?, ?);", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written")
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
