import argparse
import sqlite3
import os

"""
synthetic_db_generator.py
------------------------
Creates a VERY SMALL sqlite database that contains only the minimal set of data
needed to answer the question about the variation (difference) of excluded
restricted shares between the years 2016 and 2015.

Schema
======
Table: excluded_restricted_shares
    year INTEGER PRIMARY KEY  -- the fiscal year
    shares_million REAL       -- number of restricted shares excluded (in millions)

For the base environment we keep the schema intentionally simple (it will be
expanded later in the augmented version).
"""

def build_minimal_db(db_path: str):
    # Remove an existing file so that re-running the script produces
    # a fresh database every time.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the sole table needed for the calculation.
    cur.execute(
        """
        CREATE TABLE excluded_restricted_shares (
            year INTEGER PRIMARY KEY,
            shares_million REAL
        );
        """
    )

    # Insert the synthetic (but numerically correct) data.
    # Values taken from the scenario description:
    #     2016 – 4.5 million shares excluded
    #     2015 – 5.3 million shares excluded
    # We also add 2014 just to resemble the original narrative, although it is
    # not strictly required for the answer.
    rows = [
        (2014, 0.0),   # placeholder / noise value
        (2015, 5.3),
        (2016, 4.5),
    ]
    cur.executemany("INSERT INTO excluded_restricted_shares VALUES (?, ?);", rows)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be stored",
    )
    args = parser.parse_args()

    build_minimal_db(args.output)


if __name__ == "__main__":
    main()
